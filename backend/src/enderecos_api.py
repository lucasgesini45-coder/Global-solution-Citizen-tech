"""Busca de endereços e rotas reais de caminhada, com limites explícitos.

Photon é um servidor de demonstração com limite de uso; produção exige
instância própria/provedor contratado. A rota a pé necessita ORS_API_KEY.
"""
from __future__ import annotations

import json
import math
import os
import re
import time
import unicodedata
from functools import lru_cache
from threading import Lock
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from fastapi import APIRouter, HTTPException, Query
from backend.src.acessos_locais import buscar_acessos
from backend.src.catalogo_saude import buscar_saude
from backend.src import entradas_mapa
from pydantic import BaseModel, Field

router = APIRouter(tags=["Endereços e rotas reais"])
PHOTON_URL = os.getenv("PHOTON_API_URL", "https://photon.komoot.io/api").strip()
ORS_URL = "https://api.openrouteservice.org/v2/directions/foot-walking/geojson"
AGENTE = "CitizenMobilidadeFIAP/0.2 (prototipo-academico)"
_lock = Lock()
_ultima_busca = 0.0


def _json_http(url: str, *, payload: dict | None = None, headers: dict | None = None, max_bytes: int = 400_000) -> dict:
    provedor = "Overpass" if url.startswith(entradas_mapa.URL + "?") else "Transitous" if "transitous.org" in url else "Photon"
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    h = {"User-Agent": AGENTE, "Accept": "application/json"}
    if body is not None:
        h["Content-Type"] = "application/json"
    if headers:
        h.update(headers)
    req = Request(url, data=body, headers=h, method="POST" if body is not None else "GET")
    tentativas = 2 if payload is None else 1
    for indice in range(tentativas):
        try:
            with urlopen(req, timeout=12) as response:
                return json.loads(response.read(max_bytes + 1).decode("utf-8"))
        except HTTPError as exc:
            if exc.code == 429:
                if indice + 1 < tentativas:
                    time.sleep(2)
                    continue
                raise HTTPException(status_code=503, detail=f"O serviço {provedor} atingiu seu limite temporário de consultas. Tente novamente em alguns instantes.") from exc
            if exc.code in (502, 503, 504) and indice + 1 < tentativas:
                time.sleep(1)
                continue
            # Não confundir requisição inválida com falha de rede; registrar
            # a descrição HTTP devolvida pelo provedor (sem expor a URL buscada).
            detalhe = ""
            if exc.code == 400:
                try:
                    resposta_erro = exc.read(400).decode("utf-8", errors="replace")
                    detalhe = " " + " ".join(resposta_erro.split())[:160] if resposta_erro else ""
                except (OSError, ValueError, AttributeError):
                    pass
            raise HTTPException(status_code=503, detail=f"{provedor} rejeitou a busca (HTTP {exc.code}).{detalhe} Tente novamente ou marque os pontos diretamente no mapa.") from exc
        except (URLError, TimeoutError, OSError) as exc:
            if indice + 1 < tentativas:
                time.sleep(1)
                continue
            raise HTTPException(status_code=503, detail=f"Não foi possível conectar ao {provedor}. Verifique a internet do computador onde roda o backend.") from exc
        except (ValueError, UnicodeError) as exc:
            raise HTTPException(status_code=503, detail=f"O serviço {provedor} respondeu com dados inválidos.") from exc
    raise HTTPException(status_code=503, detail="Busca de endereços indisponível.")


def _texto_busca(valor):
    return " ".join("".join(c for c in unicodedata.normalize("NFKD", str(valor)).casefold()
                            if not unicodedata.combining(c)).split())


def _prioridade_endereco(item, consulta):
    """Ordena fontes juntas pelo nome procurado, sem favorecer o CNES."""
    partes = [p.strip() for p in _texto_busca(consulta).split(',')]
    alvo = partes[0]
    localidades = [p for p in partes[1:] if p and not p[0].isdigit()]
    cidade = _texto_busca(item.get('cidade', ''))
    fora_localidade = (cidade not in localidades if localidades else cidade != 'sao paulo')
    nome = _texto_busca(item.get('nome_estabelecimento') or item.get('nome', '').split(',')[0])
    rua = _texto_busca(item.get('logradouro', ''))
    ignorar = {'de', 'da', 'do', 'das', 'dos', 'e'}
    termos = set(re.findall(r'\w+', alvo)) - ignorar
    def cobertura(texto):
        return len(termos & set(re.findall(r'\w+', texto))) / max(len(termos), 1)
    frase = bool(alvo and (' ' + alvo + ' ') in (' ' + nome + ' '))
    entrada = item.get('tipo_resultado') in {'entrance', 'highway', 'barrier'} and not alvo.startswith(('entrada', 'rua ', 'avenida ', 'av. '))
    return (fora_localidade,
            nome != alvo, not frase, -cobertura(nome), entrada,
            not nome.startswith('entrada principal'), len(nome), not bool(item.get('numero')),
            -cobertura(rua + ' ' + str(item.get('numero') or '')))


def _combinar_resultados(consulta, *fontes):
    candidatos = [dict(p) for fonte in fontes for p in fonte]
    candidatos.sort(key=lambda p: _prioridade_endereco(p, consulta))
    vistos, resultados = set(), []
    for item in candidatos:
        chave = (item.get('ref_entradas') or '', _texto_busca(item.get('nome', '')),
                 item.get('lat'), item.get('lon'), item.get('numero'))
        if chave not in vistos:
            vistos.add(chave)
            resultados.append(item)
    return resultados[:20]


def _consultas_endereco(consulta):
    # Contexto da aplicação: São Paulo. Localidade escrita após vírgula é
    # preservada. Não substituir o que a pessoa digitou por uma rua presumida.
    explicita = bool(re.search(r",\s*[^\d\s]", consulta)) or "sao paulo" in _texto_busca(consulta)
    consultas = [consulta if explicita else consulta + ", São Paulo"]
    texto = _texto_busca(consulta)
    prefixos = ("rua ", "avenida ", "av. ", "av ", "r. ", "travessa ", "alameda ",
                "secretaria ", "prefeitura ", "hospital ", "maternidade ", "clinica ", "shopping ", "estacao ", "praca ", "estrada ")
    # Nomes curtos também podem designar um logradouro, não só uma cidade.
    if not explicita and not texto.startswith(prefixos) and len(texto.split()) <= 3:
        consultas.append("Rua " + consulta + ", São Paulo")
    consultas.append(consulta)
    return list(dict.fromkeys(consultas))


@lru_cache(maxsize=128)
def _buscar_cache(consulta: str) -> list[dict]:
    global _ultima_busca
    features = []
    primeira_falha = None
    sucessos = 0
    for termo in _consultas_endereco(consulta):
        with _lock:
            espera = 1.1 - (time.monotonic() - _ultima_busca)
            if espera > 0:
                time.sleep(espera)
            _ultima_busca = time.monotonic()
        # q mantém compatibilidade com o Photon público. Complementos são
        # pesquisas reais, nunca endereços ou coordenadas inventados.
        try:
            dados = _json_http(PHOTON_URL + "?" + urlencode({"q": termo, "limit": 40,
                "bbox": "-47.4,-24.2,-45.8,-23.0", "lat": -23.5505, "lon": -46.6333}))
            features.extend(dados.get("features", []))
            sucessos += 1
        except HTTPException as exc:
            primeira_falha = primeira_falha or exc
    if not sucessos and primeira_falha:
        raise primeira_falha
    resultados = []
    vistos = set()
    for item in features:
        props = item.get("properties", {})
        coords = item.get("geometry", {}).get("coordinates", [])
        if len(coords) < 2:
            continue
        lon, lat = coords[:2]
        if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in (lat, lon)):
            continue
        # Priorizar a região metropolitana de São Paulo e evitar propostas em outros países.
        if not (-24.2 <= lat <= -23.0 and -47.4 <= lon <= -45.8):
            continue
        rua = props.get("street")
        nome_local = props.get("name")
        numero = props.get("housenumber")
        partes = []
        if props.get("osm_key") == "entrance":
            tipo = props.get("osm_value")
            if not entradas_mapa.entrada_permitida({**props, "entrance": tipo}):
                continue
            rotulo = "Entrada principal" if tipo == "main" else "Entrada"
            referencia = props.get("ref")
            partes.append(f"{rotulo} {referencia}" if referencia else rotulo)
        if nome_local:
            partes.append(str(nome_local))
        if rua and str(rua).casefold() != str(nome_local or "").casefold():
            partes.append(str(rua))
        if numero:
            partes.append(str(numero))
        for campo in ("district", "city", "state"):
            valor = props.get(campo)
            if valor and str(valor).casefold() not in {parte.casefold() for parte in partes}:
                partes.append(str(valor))
        nome = ", ".join(partes)
        chave = (round(lat, 6), round(lon, 6), nome.casefold())
        ref = entradas_mapa.referencia_local(props)
        if nome and chave not in vistos:
            vistos.add(chave)
            resultados.append({**({"ref_entradas": ref} if ref else {}), "nome": nome, "lat": lat, "lon": lon,
                               "fonte": "OpenStreetMap/Photon", "numero": str(numero) if numero else None,
                               "nome_estabelecimento": str(nome_local or ""),
                               "tipo_resultado": str(props.get("osm_key") or ""),
                               "bairro": str(props.get("district") or ""),
                               "cidade": str(props.get("city") or ""),
                               "logradouro": str(rua or nome_local or "")})
    return _combinar_resultados(consulta, resultados)


@router.get("/enderecos/entradas")
def entradas(ref: str = Query(pattern=r"^[WR][1-9][0-9]{0,14}$")):
    return {"entradas": entradas_mapa.consultar(ref, _json_http)}


@router.get("/enderecos/sugestoes")
def sugestoes(q: str = Query(min_length=4, max_length=120), numero: str = ""):
    global _ultima_busca
    consulta = " ".join(q.strip().split())
    # Ditado: "Rua Mairinque, número 125" vira "Rua Mairinque, 125".
    consulta = re.sub(r"\b(?:número|numero|n[º°])\s*(?=\d)", "", consulta, flags=re.I)
    consulta = " ".join(consulta.split())
    numero = numero.strip()
    if numero and not re.fullmatch(r"[0-9]{1,6}[A-Za-z]?(?:[-/][0-9A-Za-z]{1,6})?", numero):
        raise HTTPException(status_code=422, detail="Informe um número de imóvel válido, como 125 ou 125A.")
    if not numero:
        encontrado = re.search(r",\s*(\d{1,6}[A-Za-z]?)(?:\s*,|$)", consulta)
        numero = encontrado.group(1) if encontrado else ""
    else:
        # O campo separado substitui um número anterior, sem acumular 125, 130.
        consulta, substituicoes = re.subn(
            r",\s*\d{1,6}[A-Za-z]?(?:[-/][0-9A-Za-z]{1,6})?(?=\s*,|$)",
            ", " + numero, consulta, count=1,
        )
        if not substituicoes:
            consulta += ", " + numero
    if len(consulta) < 4:
        return {"resultados": [], "fonte": "OpenStreetMap/Photon"}
    catalogo = buscar_saude(consulta, numero)
    acessos = buscar_acessos(q) + catalogo["acessos"]
    # CNES é uma fonte complementar. Uma clínica em um shopping não deve
    # impedir a consulta ao próprio shopping ou a outros locais no mapa.
    aviso_busca = None
    try:
        gerais = _buscar_cache(consulta)
    except HTTPException:
        if not acessos and not catalogo['resultados']:
            raise
        gerais = []
        aviso_busca = ('Busca geral temporariamente indisponível. Exibindo somente os dados locais disponíveis; '
                       'a lista pode estar incompleta. Tente novamente em alguns instantes.')
    resultados = _combinar_resultados(consulta, catalogo['resultados'], gerais)
    for item in resultados:
        if item.get("ref_entradas"):
            documentados = buscar_acessos("", ref=item["ref_entradas"])
            if documentados:
                item["acessos_documentados"] = documentados
        item["numero_solicitado"] = numero or None
        item["numero_confirmado"] = bool(numero and str(item.get("numero") or "").casefold() == numero.casefold())
        numeros = str(item.get("numero") or "")
        if (numero and re.fullmatch(r"[0-9]+(?:\s*[/;]\s*[0-9]+)+", numeros)
                and numero in re.split(r"\s*[/;]\s*", numeros)):
            item["numero_compartilhado"] = True
            item["aviso_numero"] = (
                f"Ponto aproximado. O mapa agrupa os números {numeros}. "
                f"Confirme no local a entrada do número {numero}."
            )
            continue
        item["aviso_numero"] = (
            "Número não confirmado pela fonte. Confira o ponto no mapa antes de calcular."
            if numero and not item["numero_confirmado"] else None
        )
    fontes = list(dict.fromkeys(p.get('fonte') for p in resultados if p.get('fonte')))
    return {"resultados": resultados, "acessos": acessos, "aviso": aviso_busca,
            "fonte": " + ".join(fontes) or ("Catálogo de acessos documentados" if acessos and not resultados else "OpenStreetMap/Photon"),
            "catalogo_saude": {k:v for k,v in catalogo.items() if k not in ("resultados","acessos")}}



class Coordenadas(BaseModel):
    lat: float = Field(ge=-90, le=90, allow_inf_nan=False)
    lon: float = Field(ge=-180, le=180, allow_inf_nan=False)


class RotaRealPedido(BaseModel):
    origem: Coordenadas
    destino: Coordenadas
    modal: str = "ape"
    evitar_escadas: bool = False
    priorizar_menos_caminhada: bool = False


class AcessibilidadeNaoConfirmada(HTTPException):
    """A fonte atual não permite atender à restrição sem degraus."""

    def __init__(self):
        super().__init__(
            status_code=409,
            detail=(
                "Não foi possível confirmar um percurso sem degraus. "
                "Ainda não temos informações verificadas sobre os acessos, "
                "rampas e elevadores de todo o trajeto. "
                "Nenhuma rota foi recomendada para essa necessidade."
            ),
            headers={"X-Codigo-Erro": "acessibilidade_nao_confirmada"},
        )


@router.post("/rotas/reais")
def rota_real(pedido: RotaRealPedido):
    # Transitous e o fallback ORS não têm uma fonte verificada conectada
    # para todos os trechos. Não tratar uma preferência como comprovação.
    # Fora do try: o fallback não pode contornar esta restrição.
    if pedido.evitar_escadas:
        raise AcessibilidadeNaoConfirmada()

    # Roteamento multimodal, com trajetos reais do provedor (sem linhas retas).
    # Import local evita importação circular com os utilitários HTTP deste módulo.
    from .transitous_api import consultar_transitous
    try:
        resultado = consultar_transitous(
            pedido.origem, pedido.destino, pedido.modal,
            priorizar_menos_caminhada=pedido.priorizar_menos_caminhada,
        )
        resultado["acessibilidade"] = {
            "status": "NAO_VERIFICADA",
            "solicitou_sem_degraus": pedido.evitar_escadas,
            "aviso": "A rota não possui comprovação atualizada de elevadores, rampas ou acesso sem degraus. Não é possível garantir acessibilidade.",
        }
        for alternativa in resultado.get("alternativas", []):
            alternativa["acessibilidade"] = dict(resultado["acessibilidade"])
        return resultado
    except HTTPException as exc:
        # Compatibilidade: caso o provedor comunitário falhe, a rota a pé
        # pode usar a chave OpenRouteService configurada pelo desenvolvedor.
        key = os.getenv("ORS_API_KEY", "").strip()
        if pedido.modal != "ape" or not key:
            raise
    dados = _json_http(ORS_URL,
                       payload={"coordinates": [
                           [pedido.origem.lon, pedido.origem.lat],
                           [pedido.destino.lon, pedido.destino.lat],
                       ]},
                       headers={"Authorization": key})
    features = dados.get("features", [])
    if not features:
        raise HTTPException(status_code=404, detail="Não foi encontrada rota a pé.")
    feature = features[0]
    geometry = feature.get("geometry", {}).get("coordinates", [])
    summary = feature.get("properties", {}).get("summary", {})
    trajeto = [[float(lat), float(lon)] for lon, lat in geometry]
    return {
        "tipo": "rota_real", "fonte": "openrouteservice / OpenStreetMap",
        "modal": "ape", "tempo_min": round(summary.get("duration", 0)/60),
        "distancia_m": round(summary.get("distance", 0)),
        "tarifa_centavos": 0,
        "seguranca": {"status": "nao_verificada", "exposicao": None},
        "acessibilidade": {"status": "NAO_VERIFICADA",
                           "solicitou_sem_degraus": pedido.evitar_escadas,
                           "aviso": "Acessibilidade do percurso não verificada."},
        "trajeto": trajeto,
        "trechos": [{"modal": "WALK", "trajeto": trajeto, "linha": None,
                    "de": "Origem", "para": "Destino",
                    "tempo_min": round(summary.get("duration", 0)/60)}],
        "aviso": "Tempo estimado para caminhada; condições de segurança não verificadas.",
    }
