"""Busca de endereços e rotas reais de caminhada, com limites explícitos.

Photon é um servidor de demonstração com limite de uso; produção exige
instância própria/provedor contratado. A rota a pé necessita ORS_API_KEY.
"""
from __future__ import annotations

import json
from datetime import datetime
import logging
import math
import os
import re
import socket
import ssl
import time
import unicodedata
from pathlib import Path
from collections import OrderedDict
from threading import Lock
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

router = APIRouter(tags=["Endereços e rotas reais"])
PHOTON_URL = os.getenv("PHOTON_API_URL", "").strip() or "https://photon.komoot.io/api"
PHOTON_FALLBACK_URL = os.getenv("PHOTON_FALLBACK_URL", "").strip()
CATALOGO_PONTOS = Path(__file__).resolve().parents[1] / "data" / "pontos_publicos.json"
logger = logging.getLogger(__name__)
ORS_URL = "https://api.openrouteservice.org/v2/directions/foot-walking/geojson"
AGENTE = "CitizenMobilidadeFIAP/0.2 (prototipo-academico)"
_lock = Lock()
_ultima_busca = 0.0
# Cache efêmero, limitado e com validade por consulta; nunca persistido em disco.
CACHE_TTL_SEGUNDOS = 300
CACHE_VAZIO_TTL_SEGUNDOS = 60
CACHE_MAX_ENTRADAS = 128
_cache_lock = Lock()
_cache_enderecos: OrderedDict[str, tuple[float, list[dict]]] = OrderedDict()


def _tipo_falha_conexao(exc: BaseException) -> str:
    # URLError pode encapsular DNS, timeout e TLS. Não registrar a exceção
    # textual, URL, parâmetros, cabeçalhos ou o endereço pesquisado.
    causa = exc.reason if isinstance(exc, URLError) else exc
    if isinstance(causa, socket.gaierror):
        return "dns"
    if isinstance(causa, ssl.SSLError):
        return "tls"
    if isinstance(causa, TimeoutError):
        return "timeout"
    if isinstance(causa, ConnectionError):
        return "conexao"
    return "rede"


def _json_http(url: str, *, payload: dict | None = None, headers: dict | None = None, max_bytes: int = 400_000) -> dict:
    provedor = "Transitous" if "transitous.org" in url else "OpenRouteService" if url.startswith(ORS_URL) else "Photon"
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
                bruto = response.read(max_bytes + 1)
                if len(bruto) > max_bytes:
                    raise HTTPException(status_code=503, detail=f"O serviço {provedor} excedeu o limite de resposta.")
                dados = json.loads(bruto.decode("utf-8"))
                if not isinstance(dados, dict):
                    raise ValueError("Resposta JSON não é um objeto")
                return dados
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
            logger.warning("Provedor %s: falha de conexão (%s), tentativa %d/%d",
                           provedor, _tipo_falha_conexao(exc), indice + 1, tentativas)
            if indice + 1 < tentativas:
                time.sleep(1)
                continue
            raise HTTPException(status_code=503, detail=f"Não foi possível conectar ao {provedor}. Tente novamente em instantes ou marque os pontos diretamente no mapa.") from exc
        except (ValueError, UnicodeError) as exc:
            raise HTTPException(status_code=503, detail=f"O serviço {provedor} respondeu com dados inválidos.") from exc
    raise HTTPException(status_code=503, detail="Busca de endereços indisponível.")


def _buscar_cache(consulta: str) -> list[dict]:
    agora = time.monotonic()
    with _cache_lock:
        # Remover expirados também de outras consultas; sem reutilizar dados vencidos.
        for chave in [k for k, (expira, _) in _cache_enderecos.items() if expira <= agora]:
            del _cache_enderecos[chave]
        if consulta in _cache_enderecos:
            _cache_enderecos.move_to_end(consulta)
            return _cache_enderecos[consulta][1]
    try:
        resultados = _consultar_photon(consulta)
    except HTTPException as exc:
        if exc.status_code != 503:
            raise
        resultados = []
        causa = exc.__cause__
        # Não contornar HTTP 429, nem enviar uma requisição inválida a outro serviço.
        transitoria = (isinstance(causa, HTTPError) and causa.code in (502, 503, 504)) or (
            not isinstance(causa, HTTPError) and isinstance(causa, (URLError, TimeoutError, OSError))
        )
        if transitoria and PHOTON_FALLBACK_URL and PHOTON_FALLBACK_URL != PHOTON_URL:
            try:
                resultados = _consultar_photon(consulta, PHOTON_FALLBACK_URL)
            except HTTPException as secundario:
                if secundario.status_code != 503:
                    raise
        if not resultados:
            resultados = _buscar_pontos_publicos(consulta)
        if not resultados:
            raise
    # Também utilizar o catálogo exato quando o provedor responde sem resultados.
    # Ele não contém imóveis particulares nem aceita números inferidos.
    if not resultados:
        resultados = _buscar_pontos_publicos(consulta)
    degradado = any(p.get("modo") == "catalogo_local" for p in resultados)
    ttl = CACHE_TTL_SEGUNDOS if resultados and not degradado else CACHE_VAZIO_TTL_SEGUNDOS
    with _cache_lock:
        _cache_enderecos[consulta] = (time.monotonic() + ttl, resultados)
        _cache_enderecos.move_to_end(consulta)
        while len(_cache_enderecos) > CACHE_MAX_ENTRADAS:
            _cache_enderecos.popitem(last=False)
    return resultados


def _limpar_cache():
    with _cache_lock:
        _cache_enderecos.clear()


# Preserva a interface de limpeza utilizada pelos testes existentes.
_buscar_cache.cache_clear = _limpar_cache


def _normalizar_ponto(texto: str) -> str:
    simples = unicodedata.normalize("NFKD", texto.casefold())
    return " ".join("".join(c if c.isalnum() else " " for c in simples if not unicodedata.combining(c)).split())


def _buscar_pontos_publicos(consulta: str) -> list[dict]:
    """Somente locais públicos previamente registrados, não endereços inventados."""
    q = _normalizar_ponto(consulta)
    if len(q) < 4:
        return []
    try:
        base = json.loads(CATALOGO_PONTOS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    resultados = []
    for p in base["pontos"]:
        # Apenas correspondência exata do nome público ou do nome + município.
        # Não inferir números de imóveis, bairros ou endereços desconhecidos.
        nomes = {p["consulta"], p["consulta"].split(",")[0], p["nome"], p["nome"].split(",")[0]}
        if q not in {_normalizar_ponto(n) for n in nomes}:
            continue
        lat, lon = p["lat"], p["lon"]
        if not (-24.2 <= lat <= -23.0 and -47.4 <= lon <= -45.8):
            continue
        resultados.append({"nome": p["nome"], "lat": lat, "lon": lon,
                           "fonte": p["fonte"], "modo": "catalogo_local",
                           "data_consulta": base["data_consulta"]})
    return resultados[:10]


def _rua_normalizada(texto: str) -> str:
    palavras = _normalizar_ponto(texto).split()
    abreviacoes = {"r": "rua", "av": "avenida", "al": "alameda",
                   "trav": "travessa", "rod": "rodovia", "estr": "estrada"}
    if palavras:
        palavras[0] = abreviacoes.get(palavras[0], palavras[0])
    return " ".join(palavras)


def _numero_normalizado(valor) -> str:
    return re.sub(r"\s+", "", str(valor or "").strip().casefold())


def _extrair_endereco_numerado(consulta: str) -> tuple[str, str] | None:
    # Aceitar rua + número explícito, sem interpretar CEP, linha de ônibus
    # ou nomes como "Rua 7 de Setembro" como número de imóvel.
    partes = [p.strip() for p in consulta.split(",")]
    via = partes[0]
    padrao = r"^(?:rua|r\.?|avenida|av\.?|alameda|al\.?|travessa|trav\.?|estrada|estr\.?|rodovia|rod\.?|praça|praca)\s+"
    if not re.match(padrao, via, re.I):
        return None
    numero = r"\d{1,6}[a-zA-Z]?"
    if len(partes) > 1:
        separado = re.fullmatch(r"(?:n[º°o.]?\s*)?(" + numero + r")", partes[1], re.I)
        if separado:
            return _rua_normalizada(via), _numero_normalizado(separado.group(1))
    explicito = re.fullmatch(r"(.+?)\s+(?:n[º°o.]?|número|numero)\s*(" + numero + r")", via, re.I)
    if explicito:
        return _rua_normalizada(explicito.group(1)), _numero_normalizado(explicito.group(2))
    final = re.fullmatch(r"(.+?)\s+(" + numero + r")", via)
    # "Rua 7" pode ser o próprio nome; não inferir um número nesse caso.
    if final and len(final.group(1).split()) >= 2:
        return _rua_normalizada(final.group(1)), _numero_normalizado(final.group(2))
    return None


def _consultar_photon(consulta: str, url: str | None = None) -> list[dict]:
    global _ultima_busca
    # Somente consultas nao encontradas no cache precisam aguardar o provedor.
    with _lock:
        espera = 1.1 - (time.monotonic() - _ultima_busca)
        if espera > 0:
            time.sleep(espera)
        _ultima_busca = time.monotonic()
    # Priorizar compatibilidade com Photon público: q é o único parâmetro necessário.
    # A região de São Paulo é filtrada depois da resposta, no backend.
    params = urlencode({"q": consulta, "limit": 10})
    dados = _json_http((url or PHOTON_URL) + "?" + params)
    resultados = []
    vistos = set()
    numerado = _extrair_endereco_numerado(consulta)
    features = dados.get("features")
    if not isinstance(features, list):
        raise HTTPException(status_code=503, detail="O serviço Photon respondeu com dados inválidos.")
    for item in features:
        if not isinstance(item, dict):
            continue
        props = item.get("properties")
        geometry = item.get("geometry")
        if not isinstance(props, dict) or not isinstance(geometry, dict):
            continue
        coords = geometry.get("coordinates")
        if not isinstance(coords, list) or len(coords) < 2:
            continue
        lon, lat = coords[:2]
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in (lat, lon)):
            continue
        # Priorizar a região metropolitana de São Paulo e evitar propostas em outros países.
        if not (-24.2 <= lat <= -23.0 and -47.4 <= lon <= -45.8):
            continue
        rua = props.get("street")
        nome_local = props.get("name")
        numero = props.get("housenumber")
        correspondencia = None
        if numerado:
            via, solicitado = numerado
            # Uma referência sem número deve ser a própria via, não um POI
            # desconhecido. Nunca substituir o número pelo número vizinho.
            candidato = rua or nome_local
            if not isinstance(candidato, str) or _rua_normalizada(candidato) != via:
                continue
            encontrado = _numero_normalizado(numero)
            if encontrado and encontrado != solicitado:
                continue
            correspondencia = "numero_correspondente" if encontrado else "referencia_aproximada"
        partes = []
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
        if nome and chave not in vistos:
            vistos.add(chave)
            resultado = {"nome": nome, "lat": lat, "lon": lon,
                         "fonte": "OpenStreetMap/Photon",
                         "modo": "photon_alternativo" if url else "photon"}
            if numerado:
                resultado.update({"precisao": correspondencia,
                                  "numero_solicitado": numerado[1],
                                  "numero_encontrado": str(numero) if numero else None})
            resultados.append(resultado)
    if numerado:
        resultados.sort(key=lambda p: p["precisao"] != "numero_correspondente")
    return resultados


@router.get("/enderecos/sugestoes")
def sugestoes(q: str = Query(min_length=4, max_length=120)):
    global _ultima_busca
    consulta = " ".join(q.strip().split())
    if len(consulta) < 4:
        return {"resultados": [], "fonte": "OpenStreetMap/Photon"}
    resultados = _buscar_cache(consulta)
    modo = resultados[0].get("modo", "photon") if resultados else "photon"
    fonte = "Catálogo local de pontos públicos" if modo == "catalogo_local" else "OpenStreetMap/Photon"
    return {"resultados": resultados, "fonte": fonte, "modo": modo}


class Coordenadas(BaseModel):
    lat: float = Field(ge=-90, le=90, allow_inf_nan=False)
    lon: float = Field(ge=-180, le=180, allow_inf_nan=False)


class RotaRealPedido(BaseModel):
    origem: Coordenadas
    destino: Coordenadas
    modal: str = "ape"
    evitar_escadas: bool = False
    priorizar_menos_caminhada: bool = False
    pagamento: str | None = None
    perfil_tarifario: str = "comum"
    elegibilidade_declarada: bool = False
    partida: datetime | None = None


class AcessibilidadeNaoConfirmada(HTTPException):
    """Não recomendar um percurso obrigatório sem evidência atual por trecho."""
    def __init__(self):
        super().__init__(
            status_code=409,
            detail=("Não foi possível confirmar um percurso sem degraus com os dados atuais. "
                    "Nenhuma rota foi recomendada. Consulte a operadora sobre os acessos e elevadores."),
            headers={"X-Codigo-Erro": "acessibilidade_nao_confirmada"},
        )


@router.post("/rotas/reais")
def rota_real(pedido: RotaRealPedido):
    # Sem fonte operacional validada, nem Transitous nem ORS comprovam esta exigência.
    if pedido.evitar_escadas:
        raise AcessibilidadeNaoConfirmada()
    # Roteamento multimodal, com trajetos reais do provedor (sem linhas retas).
    # Import local evita importação circular com os utilitários HTTP deste módulo.
    from .transitous_api import consultar_transitous
    try:
        resultado = consultar_transitous(
            pedido.origem, pedido.destino, pedido.modal,
            priorizar_menos_caminhada=pedido.priorizar_menos_caminhada,
            **({"partida": pedido.partida} if pedido.partida is not None else {}),
        )
        from .rotas.tarifas_reais import calcular_tarifa_real
        acessibilidade = {
            "status": "NAO_VERIFICADA",
            "solicitou_sem_degraus": pedido.evitar_escadas,
            "aviso": "A rota não possui comprovação atualizada de elevadores, rampas ou acesso sem degraus. Não é possível garantir acessibilidade.",
        }
        def precificar(rota):
            tarifa = calcular_tarifa_real(rota.get("etapas", []), pedido.pagamento,
                                          pedido.perfil_tarifario, pedido.elegibilidade_declarada)
            return {**rota, "tarifa": tarifa, "tarifa_centavos": tarifa["total_centavos"],
                    "acessibilidade": acessibilidade}
        alternativas = [precificar(r) for r in resultado.get("alternativas", [])]
        if not alternativas:
            alternativas = [precificar({k: v for k, v in resultado.items() if k != "alternativas"})]
        criterios = {"mais_rapido": "duracao_segundos", "menos_caminhada": "caminhada_m",
                     "menos_baldeacoes": "baldeacoes", "mais_economico": "tarifa_centavos"}
        for rota in alternativas:
            rota["classificacoes"] = []
        for rotulo, campo in criterios.items():
            conhecidas = [r for r in alternativas if r.get(campo) is not None]
            if campo == "tarifa_centavos":
                conhecidas = [r for r in conhecidas if r["tarifa"]["status"] == "confirmada"]
            if conhecidas:
                minimo = min(r[campo] for r in conhecidas)
                for rota in conhecidas:
                    if rota[campo] == minimo:
                        rota["classificacoes"].append(rotulo)
        return {**alternativas[0], "alternativas": alternativas}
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
