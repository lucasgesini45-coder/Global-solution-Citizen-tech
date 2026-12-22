"""Integração acadêmica com Transitous (MOTIS v6) para traçados verificáveis.

A API pública é best-effort, destinada a projetos não comerciais open-source.
Não estimamos tarifas, segurança ou geometria quando o provedor não informar.
Fonte: https://transitous.org/api/ e https://transitous.org/sources/
"""
from __future__ import annotations

import copy
import math
import os
import re
import unicodedata
from datetime import datetime, timezone
from urllib.parse import urlencode

from fastapi import HTTPException

from .cache_ttl import CacheTTL
from .enderecos_api import _json_http
from .rotas.tarifas_reais import operador_publicado, SP
from .rotas.catalogo_tarifario import vigencia_em

TRANSITOUS_URL = "https://api.transitous.org/api/v6/plan"
_CACHE_PLANO = CacheTTL(ttl_segundos=30, max_entradas=32)
MARGEM_FOLGA_SEGUNDOS = 120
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


def horario_iso(valor):
    """Preserva somente horários absolutos com fuso, informados pelo provedor."""
    if not isinstance(valor, str):
        return None
    try:
        dt = datetime.fromisoformat(valor.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc).isoformat() if dt.tzinfo is not None else None
    except (ValueError, OverflowError):
        return None


def horarios_onibus(viagem: dict) -> list[dict]:
    """Inclui inclusive etapas de ônibus sem geometria, sem inferir horários."""
    saida = []
    for indice, item in enumerate(viagem.get("legs", []), 1):
        if str(item.get("mode", "")).upper() != "BUS":
            continue
        de, para = item.get("from") or {}, item.get("to") or {}
        linha, _ = identificar_linha(item)
        tempo_real = item.get("realTime") is True
        partida_programada = horario_iso(item.get("scheduledStartTime")) or horario_iso(de.get("scheduledDeparture"))
        chegada_programada = horario_iso(item.get("scheduledEndTime")) or horario_iso(para.get("scheduledArrival"))
        partida = horario_iso(item.get("startTime")) or horario_iso(de.get("departure"))
        chegada = horario_iso(item.get("endTime")) or horario_iso(para.get("arrival"))
        saida.append({
            "etapa": indice, "linha": linha, "sentido": item.get("headsign"),
            "operadora": item.get("agencyName"), "operadora_id": item.get("agencyId"),
            "codigo_linha": item.get("routeShortName"),
            "ponto": de.get("name"), "ponto_id": de.get("stopId"),
            "desembarque": para.get("name"), "desembarque_id": para.get("stopId"),
            "partida_programada": partida_programada, "chegada_programada": chegada_programada,
            "partida": partida or partida_programada, "chegada": chegada or chegada_programada,
            "tempo_real": tempo_real and partida is not None,
            "viagem_id": item.get("tripId"),
        })
    return saida


def coordenadas_ponto(ponto):
    lat, lon = ponto.get("lat"), ponto.get("lon")
    if all(isinstance(x, (int,float)) and math.isfinite(x) for x in (lat,lon)) and -90 <= lat <= 90 and -180 <= lon <= 180:
        return {"lat":lat,"lon":lon}
    return None



def _numero(valor):
    return valor if type(valor) in (int, float) and math.isfinite(valor) and valor >= 0 else None


def _horario(valor):
    if not isinstance(valor, str):
        return None
    try:
        data = datetime.fromisoformat(valor.replace("Z", "+00:00"))
        return data if data.tzinfo is not None else None
    except ValueError:
        return None


# Identificadores confrontados com o GTFS SPTrans arquivado em 07/12/2026.
# A conexão documentada não fornece uma polilinha nem a distância integral.
PINHEIROS = {
    "br-sao-paulo_18966": ("br-sao-paulo_CPTM L09", "Pinheiros"),
    "br-sao-paulo_6311287": ("br-sao-paulo_METRÔ L4", "Pinheiros Metrô"),
}
FONTE_PINHEIROS = "https://trilhos.motiva.com.br/linha-4-amarela/estacoes/pinheiros/"

def _transferencia_pinheiros(legs, i, inicio):
    if not inicio:
        return None
    dia = inicio.astimezone(SP).date()
    vigencia = vigencia_em(dia)
    if not vigencia or not vigencia["verificado_em"] <= dia <= vigencia["revisar_ate"]:
        return None
    if i == 0 or i+1 >= len(legs):
        return None
    a, w, b = legs[i-1:i+2]
    if not all(isinstance(e,dict) for e in (a,w,b)):
        return None
    if w.get("mode") != "WALK" or any(e.get("mode") not in MODOS_FERROVIARIOS for e in (a,b)):
        return None
    p, q = w.get("from") or {}, w.get("to") or {}
    x,y=p.get("stopId"),q.get("stopId")
    if x not in PINHEIROS or y not in PINHEIROS or x==y:
        return None
    if (a.get("routeId"),b.get("routeId")) != (PINHEIROS[x][0],PINHEIROS[y][0]):
        return None
    if (a.get("to") or {}).get("stopId")!=x or (b.get("from") or {}).get("stopId")!=y:
        return None
    return {"estacao":"Pinheiros","status":"conexao_documentada",
            "fonte_url":FONTE_PINHEIROS,"verificado_em":vigencia["verificado_em"].isoformat(),
            "instrucao":"Siga a sinalização interna para a linha de destino, permanecendo na área paga.",
            "aviso":"Integração gratuita documentada; percurso interno, duração efetiva e acessibilidade não verificados.",
            "stop_id_origem":x,"stop_id_destino":y}

def _etapas(viagem):
    """Preserva etapas mesmo sem geometria; rejeita cronologia impossível."""
    etapas = []
    anterior = None
    completos = True
    legs = viagem.get("legs", [])
    for i, leg in enumerate(legs):
        if not isinstance(leg, dict):
            return None, "invalido"
        a, b = leg.get("from") or {}, leg.get("to") or {}
        inicio, fim = _horario(leg.get("startTime")), _horario(leg.get("endTime"))
        duracao = _numero(leg.get("duration"))
        if leg.get("duration") is not None and duracao is None:
            return None, "invalido"
        if (inicio and fim and fim < inicio) or (anterior and inicio and inicio < anterior):
            return None, "invalido"
        completos = completos and inicio is not None and fim is not None
        anterior = fim or anterior
        linha, cor = identificar_linha(leg)
        geometria = decodificar_polilinha(leg.get("legGeometry") or {})
        etapa = {
            "modal": str(leg.get("mode", "")).upper(),
            "inicio_geo": coordenadas_ponto(a), "fim_geo": coordenadas_ponto(b),
            "linha": linha, "cor_linha": cor,
            "operador": leg.get("agencyName") or None,
            "operador_id": leg.get("agencyId") or None,
            "route_id": leg.get("routeId") or None,
            "route_short_name": leg.get("routeShortName") or None,
            "agency_url": leg.get("agencyUrl") or None,
            "de": a.get("name"), "para": b.get("name"),
            "embarque": inicio.isoformat() if inicio else None,
            "desembarque": fim.isoformat() if fim else None,
            "tempo_min": round(duracao / 60) if duracao is not None else None,
            "duracao_segundos": duracao,
            "paradas": [
                {"nome": p["name"], "lat": p["lat"], "lon": p["lon"]}
                for p in (leg.get("intermediateStops") or [])
                if isinstance(p, dict) and p.get("name")
                and type(p.get("lat")) in (int, float)
                and type(p.get("lon")) in (int, float)
                and -90 <= p["lat"] <= 90 and -180 <= p["lon"] <= 180
            ],
            "distancia_m": _numero(leg.get("distance")),
            "destino_linha": leg.get("headsign") or None,
            "horario_tipo": "tempo_real" if leg.get("realTime") is True else (
                "programado" if leg.get("realTime") is False else "nao_informado"),
            "trajeto": geometria if len(geometria) >= 2 else [],
            "geometria_disponivel": len(geometria) >= 2,
        }
        transferencia = _transferencia_pinheiros(legs,i,inicio)
        if transferencia:
            etapa["transferencia_interna"] = transferencia
        etapa.update(operador_publicado(etapa, inicio.astimezone(SP).date() if inicio else None))
        etapas.append(etapa)
    return etapas, "cronologia_consistente" if completos and etapas else "parcial"


def detalhes_temporais(etapas):
    """Deriva intervalos exclusivamente de horários informados pelo provedor."""
    if not etapas:
        return {"partida":None,"chegada":None,"espera_segundos":None,
                "caminhada_segundos":None,"transferencias":[]}
    inicios = [_horario(e.get("embarque")) for e in etapas]
    fins = [_horario(e.get("desembarque")) for e in etapas]
    intervalos = [(b-a).total_seconds() if a and b and b >= a else None
                  for a,b in zip(fins,inicios[1:])]
    caminhada = [e.get("duracao_segundos") for e in etapas if e.get("modal")=="WALK"]
    indices = [i for i,e in enumerate(etapas) if e.get("modal") in MODOS_ONIBUS | MODOS_FERROVIARIOS]
    transferencias=[]
    for i,j in zip(indices,indices[1:]):
        a,b=etapas[i],etapas[j]
        inicio,fim=fins[i],inicios[j]
        intervalo_seg = (fim - inicio).total_seconds() if inicio and fim and fim >= inicio else None
        caminhadas_trecho = [
            _numero(e.get("duracao_segundos"))
            for e in etapas[i + 1 : j]
            if e.get("modal") == "WALK"
        ]
        if not caminhadas_trecho:
            caminhada_seg = 0
        elif any(x is None for x in caminhadas_trecho):
            caminhada_seg = None
        else:
            caminhada_seg = sum(caminhadas_trecho)
        margem_seg = (
            intervalo_seg - caminhada_seg
            if intervalo_seg is not None and caminhada_seg is not None
            else None
        )
        if margem_seg is None:
            situacao = "nao_verificada"
        elif margem_seg < 0:
            situacao = "incompativel"
        elif margem_seg < MARGEM_FOLGA_SEGUNDOS:
            situacao = "apertada"
        else:
            situacao = "compativel"
        transferencias.append({
            "desembarque": a.get("para"),
            "embarque": b.get("de"),
            "linha_anterior": a.get("linha"),
            "linha_seguinte": b.get("linha"),
            "intervalo_segundos": intervalo_seg,
            "caminhada_segundos": caminhada_seg,
            "margem_segundos": margem_seg,
            "situacao": situacao,
        })
    return {"partida":etapas[0].get("embarque"),"chegada":etapas[-1].get("desembarque"),
            "espera_segundos":sum(intervalos) if all(x is not None for x in intervalos) and all(inicios) and all(fins) else None,
            "caminhada_segundos":sum(caminhada) if all(_numero(x) is not None for x in caminhada) else None,
            "transferencias":transferencias}


def _trechos_viagem(viagem: dict, etapas: list[dict] | None = None) -> list[dict]:
    trechos = []
    for i, item in enumerate(viagem.get("legs", [])):
        modo = str(item.get("mode", "")).upper()
        trajeto = etapas[i]["trajeto"] if etapas is not None else decodificar_polilinha(item.get("legGeometry") or {})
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
                    paradas.append({"nome": str(place.get("name") or "Estação / parada"), "lat": lat, "lon": lon})
        linha, cor_linha = identificar_linha(item)
        distancia_m = item.get("distance") if modo == "WALK" else None
        if not isinstance(distancia_m, (int, float)) or not math.isfinite(distancia_m) or distancia_m < 0:
            distancia_m = None
        trechos.append({
            "cor_linha": cor_linha,
            "distancia_m": round(distancia_m) if distancia_m is not None else None,
            "paradas": paradas,
            "modal": modo, "linha": linha,
            "destino_linha": item.get("headsign") or None,
            "de": a.get("name") or "Origem", "para": b.get("name") or "Destino",
            "tempo_min": round(_numero(item.get("duration")) / 60) if _numero(item.get("duration")) is not None else None,
            "trajeto": trajeto,
        })
    return trechos


def consultar_transitous(origem, destino, modal: str, priorizar_menos_caminhada: bool = False, partida: datetime | None = None) -> dict:
    if modal not in {"ape", "onibus", "ferroviario", "todos"}:
        raise HTTPException(status_code=422, detail="Modal inválido.")
    modos = {
        "ape": "",
        "onibus": "BUS",
        "ferroviario": "SUBWAY,SUBURBAN,REGIONAL_RAIL,RAIL",
        "todos": "BUS,SUBWAY,SUBURBAN,REGIONAL_RAIL,RAIL",
    }
    params = {
        "fromPlace": f"{origem.lat:.7f},{origem.lon:.7f}",
        "toPlace": f"{destino.lat:.7f},{destino.lon:.7f}",
        "transitModes": modos[modal],
        "detailedLegs": "true",
        "detailedTransfers": "true",
        "maxTransfers": 3,
        "searchWindow": 3600,
        "maxPreTransitTime": 1800,
        "maxPostTransitTime": 1800,
        "maxMatchingDistance": 500,
    }
    if partida is not None:
        if partida.tzinfo is None or partida.utcoffset() is None:
            raise HTTPException(status_code=422, detail="Partida deve incluir fuso horário.")
        partida = partida.astimezone(timezone.utc).replace(microsecond=0)
        params["time"] = partida.isoformat().replace("+00:00", "Z")
        params["arriveBy"] = "false"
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
        url = TRANSITOUS_URL + "?" + urlencode(parametros)
        em_cache = _CACHE_PLANO.obter(url)
        if em_cache is not None:
            return copy.deepcopy(em_cache)
        try:
            dados = _json_http(url, max_bytes=3_000_000, headers=headers)
        except HTTPException as exc:
            raise HTTPException(status_code=503, detail=(
                "Não foi possível calcular a rota pelo Transitous: "
                + str(exc.detail) + " Nenhuma linha fictícia foi desenhada."
            )) from exc
        if isinstance(dados, dict):
            _CACHE_PLANO.guardar(url, copy.deepcopy(dados))
        return dados

    descartadas_horario = 0
    def horario_compativel(etapas):
        nonlocal descartadas_horario
        if partida is None:
            return True
        inicio = _horario(etapas[0].get("embarque"))
        if inicio is None or inicio < partida:
            descartadas_horario += 1
            return False
        return True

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

    def filtrar_opcoes(viagens_brutas):
        if modal in {"onibus", "ferroviario"}:
            viagens_brutas = [v for v in viagens_brutas if any(
                str(leg.get("mode", "")).upper() in permitidos for leg in v.get("legs", [])
            )]
        resultado = []
        for v in viagens_brutas[:16]:
            etapas, validacao = _etapas(v)
            if not etapas or _numero(v.get("duration")) is None or not horario_compativel(etapas):
                continue
            trechos = _trechos_viagem(v, etapas)
            if not trechos:
                continue
            if modal == "todos" and not any(t["modal"] in MODOS_ONIBUS | MODOS_FERROVIARIOS for t in etapas):
                continue
            if modal in {"onibus", "ferroviario"} and not any(t["modal"] in permitidos for t in trechos):
                continue
            if modal == "ape" and not any(t["modal"] in MODOS_A_PE for t in trechos):
                continue
            resultado.append((v, etapas, validacao, trechos))
        return resultado

    opcoes = filtrar_opcoes(viagens)
    if not opcoes and not busca_ampliada and modal != "ape":
        params_ampliados = {**params, "radius": 1000}
        resposta = buscar(params_ampliados)
        viagens = resposta.get("itineraries", [])
        if not isinstance(viagens, list):
            viagens = []
        busca_ampliada = True
        opcoes = filtrar_opcoes(viagens)
    if not opcoes and descartadas_horario:
        raise HTTPException(status_code=503, detail="O provedor retornou viagens anteriores à partida solicitada ou sem horário inicial verificável.")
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
        viagem, *_ = opcao
        caminhada = caminhar_metros(viagem)
        tempo = float(viagem.get("duration") or 999999) / 60
        if modal == "ape":
            return (False, tempo)
        # Evita escolher a viagem mais rápida quando ela exige caminhar muitos km.
        # Equivale a penalizar caminhada superior a 1,2 km com 1 min/100m extra.
        limite = 400 if priorizar_menos_caminhada else 1200
        penalidade = max(0, (caminhada - limite) / (35 if priorizar_menos_caminhada else 100)) if caminhada is not None else 0
        return (caminhada is None, tempo + penalidade)
    def montar(v, etapas, validacao, trechos):
        caminhada_m = caminhar_metros(v)
        caminhada_longa = caminhada_m is not None and caminhada_m > 1500
        faltam_trechos = len(trechos) < len(v.get("legs", []))
        lacunas = [{"etapa":i+1,"de":e["de"],"para":e["para"],"modal":e["modal"],
                    "transferencia_interna":e.get("transferencia_interna")} for i,e in enumerate(etapas) if not e["geometria_disponivel"]]
        # Não unir geometrias separadas por etapas sem traçado.
        trajeto = [pt for t in trechos for pt in t["trajeto"]] if not faltam_trechos else []
        # A distância só é exibida quando a API informa seus valores.
        distancias = [float(leg["distance"]) for leg in v.get("legs", []) if _numero(leg.get("distance")) is not None]
        distancia = round(sum(distancias)) if len(distancias) == len(v.get("legs", [])) else None
        return {
            "tipo": "rota_real", "fonte": "Transitous / MOTIS (dados GTFS e OpenStreetMap)",
            "modal": modal, "tempo_min": round(float(v.get("duration", 0)) / 60),
            "distancia_m": distancia, "tarifa_centavos": None,
            "duracao_segundos": v["duration"],
            "baldeacoes": max(0, sum(t["modal"] in MODOS_ONIBUS | MODOS_FERROVIARIOS for t in etapas) - 1) if all(t["modal"] in MODOS_ONIBUS | MODOS_FERROVIARIOS | MODOS_A_PE for t in etapas) else None,
            "seguranca": {"status": "nao_verificada", "exposicao": None},
            "trajeto": trajeto, "trechos": trechos,
            "etapas": etapas, "validacao_horarios": validacao,
            "horarios_onibus": horarios_onibus(v),
            **detalhes_temporais(etapas),
            "geometria_completa": not faltam_trechos,
            "lacunas_geometria": lacunas,
            "busca_ampliada": busca_ampliada,
            "caminhada_m": caminhada_m,
            "caminhada_longa": caminhada_longa,
            "priorizou_menos_caminhada": priorizar_menos_caminhada,
            "aviso": ("Rota informada pelo Transitous. Horários podem mudar e não há "
                      "validação independente de acessibilidade ou segurança. "
                      + (f"Atenção: esta rota exige cerca de {caminhada_m} metros a pé. Avalie outra opção de transporte. " if caminhada_longa else "")
                      + ("Busca ampliada para pontos próximos (até 1 km). " if busca_ampliada else "")
                      + ("Parte do percurso não tem traçado disponível; consulte as etapas e siga a sinalização nas transferências internas. " if faltam_trechos else "")
                      + "Dados de transporte: https://transitous.org/sources/"),
        }

    alternativas = []
    vistos = set()
    for v, etapas, validacao, trechos in sorted(opcoes, key=pontuacao):
        rota = montar(v, etapas, validacao, trechos)
        # Só eliminar duplicatas com etapas, horários, geometria e métricas iguais.
        import json
        chave = json.dumps(rota, sort_keys=True, ensure_ascii=False)
        if chave not in vistos:
            vistos.add(chave)
            alternativas.append(rota)
    return {**alternativas[0], "alternativas": alternativas}
