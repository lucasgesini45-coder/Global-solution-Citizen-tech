"""Integração acadêmica com Transitous (MOTIS v6) para traçados verificáveis.

A API pública é best-effort, destinada a projetos não comerciais open-source.
Cenários de tarifa municipal usam regras documentadas. Segurança não é pontuada.
Fonte: https://transitous.org/api/ e https://transitous.org/sources/
"""
from __future__ import annotations

import math
from decimal import Decimal, InvalidOperation
import os
import re
import unicodedata
from urllib.parse import urlencode

from fastapi import HTTPException

from .enderecos_api import _json_http
from .estimativa_tarifa import estimar_tarifas

TRANSITOUS_URL = "https://api.transitous.org/api/v6/plan"
MODOS_FERROVIARIOS = {"SUBWAY", "SUBURBAN", "REGIONAL_RAIL", "RAIL", "TRAM", "METRO"}
MODOS_ONIBUS = {"BUS"}
MODOS_A_PE = {"WALK"}

# Referências cromáticas da rede metropolitana de São Paulo (não incluem
# obras futuras). A cor WALK é reservada a cinza tracejado no frontend.
CORES_LINHAS = {
    1: ("Azul", "#0455A1"), 2: ("Verde", "#008E5A"),
    3: ("Vermelha", "#ED1C24"), 4: ("Amarela", "#F9C80E"),
    5: ("Lilás", "#9B3894"), 7: ("Rubi", "#A6192E"),
    8: ("Diamante", "#8F9498"), 9: ("Esmeralda", "#008A72"),
    10: ("Turquesa", "#008F95"), 11: ("Coral", "#F36C38"),
    12: ("Safira", "#153E84"), 13: ("Jade", "#00A5A5"),
    15: ("Prata", "#8C98A3"), 17: ("Ouro", "#B89035"),
}
NOMES_LINHAS = {nome.casefold(): num for num, (nome, _) in CORES_LINHAS.items()}


def identificar_linha(item: dict) -> tuple[str | None, str | None]:
    """Identifica uma linha mesmo se o GTFS fornecer cor incorreta/ausente."""
    modo = str(item.get("mode", "")).upper()
    cor_bruta = str(item.get("routeColor") or "").lstrip("#")
    cor_provedor = ("#" + cor_bruta if len(cor_bruta) == 6
                    and all(x in "0123456789abcdefABCDEF" for x in cor_bruta) else None)
    if modo == "WALK":
        return None, None
    if modo == "BUS":
        # Dar preferência ao código que identifica a linha no ponto (ex.: 875A-10).
        codigo = str(item.get("routeShortName") or "").strip()
        nome = str(item.get("displayName") or item.get("routeLongName") or "").strip()
        return codigo or nome or None, cor_provedor
    if modo not in MODOS_FERROVIARIOS:
        return None, None
    dados = " ".join(str(item.get(k) or "") for k in (
        "routeShortName", "routeLongName", "displayName"))
    normal = unicodedata.normalize("NFKD", dados).encode("ascii", "ignore").decode().casefold()
    numero = None
    # Evitar capturar números de códigos de ônibus ou do nome de uma estação.
    for padrao in (r"(?:linha|line|metr[o]?\s*l|cptm\s*l|^l)[\s#-]*(\d{1,2})\b",
                   r"\bl\s*[- ]?\s*(\d{1,2})\b",
                   r"^\s*(\d{1,2})\s*[- ]"):
        busca = re.search(padrao, normal)
        if busca and int(busca.group(1)) in CORES_LINHAS:
            numero = int(busca.group(1))
            break
    if numero is None:
        for nome, num in NOMES_LINHAS.items():
            if re.search(r"\b" + re.escape(nome) + r"\b", normal):
                numero = num
                break
    if numero is not None:
        nome, cor = CORES_LINHAS[numero]
        return f"Linha {numero} – {nome}", cor
    return str(item.get("displayName") or item.get("routeShortName") or "") or None, cor_provedor



def decodificar_polilinha(geometry: dict) -> list[list[float]]:
    """Decodifica coordenadas MOTIS (Google Encoded Polyline, precisão declarada)."""
    points = geometry.get("points", "") if isinstance(geometry, dict) else ""
    precision = geometry.get("precision", 6) if isinstance(geometry, dict) else 6
    if not isinstance(points, str) or not points or not isinstance(precision, int) or precision < 0 or precision > 7:
        return []
    coords, index, lat, lon = [], 0, 0, 0
    try:
        while index < len(points) and len(coords) < 12000:
            deltas = []
            for _ in range(2):
                shift, value = 0, 0
                while True:
                    if index >= len(points):
                        return []
                    byte = ord(points[index]) - 63
                    index += 1
                    if byte < 0 or byte > 63 or shift > 35:
                        return []
                    value |= (byte & 31) << shift
                    shift += 5
                    if byte < 32:
                        break
                deltas.append(~(value >> 1) if value & 1 else value >> 1)
            lat += deltas[0]
            lon += deltas[1]
            a, b = lat / (10 ** precision), lon / (10 ** precision)
            if not (-90 <= a <= 90 and -180 <= b <= 180):
                return []
            coords.append([a, b])
    except (OverflowError, ValueError):
        return []
    return coords


def _metadados_provedor(obj, campos):
    """Preserva textos da fonte sem sintetizar IDs ou interpretar horários."""
    return {campo: obj.get(campo) if isinstance(obj.get(campo), str)
            and obj[campo].strip() else None for campo in campos}


def _duracao_segundos(obj):
    valor = obj.get("duration")
    return valor if type(valor) in (int, float) and math.isfinite(valor) and valor >= 0 else None


def _trechos_viagem(viagem: dict) -> list[dict]:
    trechos = []
    for item in viagem.get("legs", []):
        modo = str(item.get("mode", "")).upper()
        trajeto = decodificar_polilinha(item.get("legGeometry") or {})
        if len(trajeto) < 2:
            # Só desenhamos geometria confirmada pelo provedor, nunca reta inventada.
            continue
        a, b = item.get("from") or {}, item.get("to") or {}
        paradas = []
        if modo in MODOS_FERROVIARIOS or modo in MODOS_ONIBUS:
            for place in [a, *(item.get("intermediateStops") or []), b]:
                if not isinstance(place, dict):
                    continue
                lat, lon = place.get("lat"), place.get("lon")
                if isinstance(lat, (int, float)) and isinstance(lon, (int, float)) and math.isfinite(lat) and math.isfinite(lon):
                    paradas.append({"nome": str(place.get("name") or "Estação / parada"), "lat": lat, "lon": lon, "metadados_provedor": _metadados_provedor(place, ("stopId", "parentId", "arrival", "departure", "scheduledArrival", "scheduledDeparture", "tz", "track"))})
        linha, cor_linha = identificar_linha(item)
        distancia_m = item.get("distance") if modo == "WALK" else None
        if not isinstance(distancia_m, (int, float)) or not math.isfinite(distancia_m) or distancia_m < 0:
            distancia_m = None
        sem_deslocamento = len({tuple(p) for p in trajeto}) < 2
        trechos.append({
            "duracao_segundos": _duracao_segundos(item),
            "metadados_provedor": {
                **_metadados_provedor(item, ("agencyName", "agencyUrl", "agencyId", "routeId", "tripId", "directionId", "startTime", "endTime", "scheduledStartTime", "scheduledEndTime")),
                "realTime": item.get("realTime") if type(item.get("realTime")) is bool else None,
                "from": _metadados_provedor(a, ("stopId", "parentId", "tz", "track")),
                "to": _metadados_provedor(b, ("stopId", "parentId", "tz", "track")),
            },
            "geometria_sem_deslocamento": sem_deslocamento,
            "aviso_geometria": (
                "O provedor não definiu um caminho entre pontos distintos nesta etapa. "
                "Confira o local da transferência; isto não confirma passagem sem degraus."
                if sem_deslocamento else None
            ),
            "cor_linha": cor_linha,
            "distancia_m": round(distancia_m) if distancia_m is not None else None,
            "paradas": paradas,
            "modal": modo, "linha": linha,
            "destino_linha": item.get("headsign") or None,
            "de": a.get("name") or "Origem", "para": b.get("name") or "Destino",
            "tempo_min": round(float(item.get("duration", 0)) / 60),
            "trajeto": trajeto,
        })
    return trechos


def tarifa_da_viagem(viagem):
    """Soma somente produtos inequívocos do MOTIS, com cobertura de cada embarque.

    Não escolhe entre passes, meios de pagamento ou categorias de passageiros.
    Valores ausentes/ambíguos permanecem desconhecidos, nunca zero.
    """
    legs = viagem.get("legs", [])
    if legs and all(leg.get("mode") == "WALK" for leg in legs):
        return 0
    transferencias = viagem.get("fareTransfers")
    if not isinstance(transferencias, list) or not transferencias:
        return None
    embarques = [leg for leg in legs if leg.get("mode") != "WALK"]
    usados = set()
    for leg in embarques:
        idx = leg.get("fareTransferIndex")
        efectivo = leg.get("effectiveFareLegIndex")
        if type(idx) is not int or not 0 <= idx < len(transferencias):
            return None
        grupo = transferencias[idx]
        if not isinstance(grupo, dict):
            return None
        produtos = grupo.get("effectiveFareLegProducts")
        if not isinstance(produtos, list) or type(efectivo) is not int or not 0 <= efectivo < len(produtos):
            return None
        usados.add(idx)
    if not embarques or usados != set(range(len(transferencias))):
        return None

    def preco_unico(opcoes):
        # O esquema pode agrupar opções em uma lista adicional. Aceitar
        # apenas um produto; formatos/alternativas desconhecidos não somam.
        while isinstance(opcoes, list) and len(opcoes) == 1:
            opcoes = opcoes[0]
        if not isinstance(opcoes, dict) or opcoes.get("currency") != "BRL":
            raise ValueError()
        categoria = opcoes.get("riderCategory")
        if categoria is not None and (not isinstance(categoria, dict) or categoria.get("isDefaultFareCategory") is not True):
            raise ValueError()
        valor = opcoes.get("amount")
        if type(valor) not in (int, float):
            raise ValueError()
        centavos = Decimal(str(valor)) * 100
        if not centavos.is_finite() or centavos != centavos.to_integral_value():
            raise ValueError()
        return int(centavos)

    total = 0
    try:
        for grupo in transferencias:
            regra = grupo.get("rule")
            produtos = grupo["effectiveFareLegProducts"]
            if regra not in (None, "A_AB", "A_AB_B", "AB"):
                return None
            if regra is None and len(produtos) != 1:
                return None
            obrigatorios = [] if regra == "AB" else produtos[:1] if regra == "A_AB" else produtos
            total += sum(preco_unico(p) for p in obrigatorios)
            transferencia = grupo.get("transferProducts", [])
            if transferencia:
                total += preco_unico(transferencia)
            elif regra == "AB":
                return None
        return total if total >= 0 else None
    except (ValueError, TypeError, KeyError, InvalidOperation):
        return None


def consultar_transitous(origem, destino, modal: str, priorizar_menos_caminhada: bool = False) -> dict:
    if modal not in {"ape", "onibus", "ferroviario", "todos"}:
        raise HTTPException(status_code=422, detail="Modal inválido.")
    modos = {
        "ape": "",
        "onibus": "BUS",
        "ferroviario": "SUBWAY,SUBURBAN,REGIONAL_RAIL,RAIL",
        "todos": "BUS,SUBWAY,SUBURBAN,REGIONAL_RAIL",
    }
    params = {
        "fromPlace": f"{origem.lat:.7f},{origem.lon:.7f}",
        "toPlace": f"{destino.lat:.7f},{destino.lon:.7f}",
        "transitModes": modos[modal],
        "detailedLegs": "true",
        "numItineraries": 12,
        "withFares": "true",
        "detailedTransfers": "true",
        "maxTransfers": 3,
        "searchWindow": 3600,
        "maxPreTransitTime": 1800,
        "maxPostTransitTime": 1800,
        "maxMatchingDistance": 500,
    }
    # Para caminhada, solicitar rota direta; para transporte público desabilitar
    # rotas diretas que poderiam descartar opções de ônibus/ferrovia.
    if modal == "ape":
        params["directModes"] = "WALK"
    else:
        # Sem directModes vazio (pode invalidar array MOTIS); remove a viagem
        # direta para evitar o corte das conexões de transporte público.
        params["maxDirectTime"] = 0
    headers = {"User-Agent": os.getenv(
        "CITIZEN_TRANSIT_USER_AGENT",
        "CitizenTechFIAP/0.3 (https://github.com/lucasgesini45-coder/Global-solution-Citizen-tech)"
    )}
    def buscar(parametros):
        try:
            return _json_http(TRANSITOUS_URL + "?" + urlencode(parametros),
                              max_bytes=3_000_000, headers=headers)
        except HTTPException as exc:
            raise HTTPException(status_code=503, detail=(
                "Não foi possível calcular a rota pelo Transitous: "
                + str(exc.detail) + " Nenhuma linha fictícia foi desenhada."
            )) from exc

    resposta = buscar(params)
    viagens = resposta.get("direct", []) if modal == "ape" else resposta.get("itineraries", [])
    if not isinstance(viagens, list):
        viagens = []
    busca_ampliada = False
    # A segunda tentativa usa apenas paradas reais dentro de um raio de 1 km.
    # Esse modo pode não entregar caminhada detalhada: jamais inventar o caminho.
    if not viagens and modal != "ape":
        params_ampliados = {**params, "radius": 1000}
        resposta = buscar(params_ampliados)
        viagens = resposta.get("itineraries", [])
        if not isinstance(viagens, list):
            viagens = []
        busca_ampliada = True
    # Filtra para garantir que o modo escolhido de fato seja utilizado.
    permitidos = MODOS_ONIBUS if modal == "onibus" else MODOS_FERROVIARIOS
    if modal in {"onibus", "ferroviario"}:
        viagens = [v for v in viagens if any(
            str(leg.get("mode", "")).upper() in permitidos for leg in v.get("legs", [])
        )]
    opcoes = []
    for v in viagens[:16]:
        trechos = _trechos_viagem(v)
        if not trechos:
            continue
        if modal in {"onibus", "ferroviario"} and not any(
            t["modal"] in permitidos for t in trechos
        ):
            continue
        if modal == "ape" and not any(t["modal"] in MODOS_A_PE for t in trechos):
            continue
        opcoes.append((v, trechos))
    if not opcoes and not busca_ampliada and modal != "ape":
        params_ampliados = {**params, "radius": 1000}
        resposta = buscar(params_ampliados)
        viagens = resposta.get("itineraries", [])
        if not isinstance(viagens, list):
            viagens = []
        busca_ampliada = True
        if modal in {"onibus", "ferroviario"}:
            viagens = [v for v in viagens if any(
                str(leg.get("mode", "")).upper() in permitidos for leg in v.get("legs", [])
            )]
        for v in viagens[:16]:
            t = _trechos_viagem(v)
            if t and (modal == "todos" or any(item["modal"] in permitidos for item in t)):
                opcoes.append((v, t))
    if not opcoes:
        raise HTTPException(status_code=404, detail=(
            "Não foram encontradas viagens com geometria disponível para esse modal, "
            "local e horário no Transitous. Tente outro horário ou local."
        ))
    # Preferir uma opção com menos deslocamento a pé, desde que a duração
    # não aumente desproporcionalmente. Distâncias desconhecidas não viram 0.
    def caminhar_metros(viagem):
        valores = [leg.get("distance") for leg in viagem.get("legs", [])
                   if str(leg.get("mode", "")).upper() == "WALK"]
        if any(not isinstance(d, (int, float)) or not math.isfinite(d) or d < 0 for d in valores):
            return None
        return round(sum(valores))
    def pontuacao(opcao):
        viagem, _ = opcao
        caminhada = caminhar_metros(viagem)
        tempo = float(viagem.get("duration") or 999999) / 60
        if modal == "ape":
            return tempo
        # Evita escolher a viagem mais rápida quando ela exige caminhar muitos km.
        # Equivale a penalizar caminhada superior a 1,2 km com 1 min/100m extra.
        limite = 400 if priorizar_menos_caminhada else 1200
        penalidade = max(0, (caminhada - limite) / (35 if priorizar_menos_caminhada else 100)) if caminhada is not None else 0
        return tempo + penalidade
    def construir(v, trechos):
        caminhada_m = caminhar_metros(v)
        caminhada_longa = caminhada_m is not None and caminhada_m > 1500
        faltam_trechos = len(trechos) < len(v.get("legs", []))
        trajeto = [pt for t in trechos for pt in t["trajeto"]]
        # A distância só é exibida quando a API informa seus valores.
        distancias = [float(leg["distance"]) for leg in v.get("legs", []) if isinstance(leg.get("distance"), (int,float))]
        distancia = round(sum(distancias)) if len(distancias) == len(v.get("legs", [])) else None
        return {
            "tipo": "rota_real", "fonte": "Transitous / MOTIS (dados GTFS e OpenStreetMap)",
            "duracao_segundos": _duracao_segundos(v),
            "metadados_provedor": _metadados_provedor(v, ("id", "startTime", "endTime")),
            "quantidade_etapas_provedor": len(v.get("legs", [])),
            "quantidade_etapas_sem_geometria": len(v.get("legs", [])) - len(trechos),
            "modal": modal, "tempo_min": round(float(v.get("duration", 0)) / 60),
            "distancia_m": distancia, "tarifa_centavos": tarifa_da_viagem(v),
            "estimativa_tarifa": estimar_tarifas(v),
            "tarifa_fonte": "Transitous / MOTIS" if tarifa_da_viagem(v) is not None else None,
            "seguranca": {"status": "nao_verificada", "exposicao": None},
            "trajeto": trajeto, "trechos": trechos,
            "busca_ampliada": busca_ampliada,
            "caminhada_m": caminhada_m,
            "caminhada_longa": caminhada_longa,
            "priorizou_menos_caminhada": priorizar_menos_caminhada,
            "aviso": ("Rota informada pelo Transitous. Horários podem mudar e não há "
                      "validação de tarifa, acessibilidade ou segurança. "
                      + (f"Atenção: esta rota exige cerca de {caminhada_m} metros a pé. Avalie outra opção de transporte. " if caminhada_longa else "")
                      + ("Busca ampliada para pontos próximos (até 1 km). " if busca_ampliada else "")
                      + ("Parte do acesso a pé não tem traçado disponível; verifique como chegar à estação ou parada. " if faltam_trechos else "")
                      + "Dados de transporte: https://transitous.org/sources/"),
        }

    alternativas = []
    vistos = set()
    for v, trechos in sorted(opcoes, key=pontuacao):
        # Horários diferentes da mesma linha/percurso não criam alternativas.
        assinatura = tuple((t["modal"], t.get("linha"), t["de"], t["para"],
                            tuple(tuple(p) for p in t["trajeto"])) for t in trechos)
        if assinatura in vistos:
            continue
        vistos.add(assinatura)
        alternativas.append(construir(v, trechos))
        if len(alternativas) == 3:
            break
    return {**alternativas[0], "alternativas": alternativas,
            "aviso_alternativas": (
                "O provedor retornou menos de três percursos distintos para esta consulta."
                if len(alternativas) < 3 else
                "Compare tempo, caminhada e tarifa. Não há classificação de segurança criminal."
            )}
