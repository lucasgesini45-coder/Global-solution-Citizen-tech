"""Consulta sob demanda de entradas vinculadas ao contorno do próprio local."""
import math
import os
import time
from functools import lru_cache
from threading import Lock
from urllib.parse import urlencode

from fastapi import HTTPException

URL = os.getenv("OVERPASS_API_URL", "https://overpass-api.de/api/interpreter")
_lock = Lock()
_ultima = 0.0


def referencia_local(props):
    tipo, codigo = props.get("osm_type"), props.get("osm_id")
    if tipo not in ("W", "R") or type(codigo) is not int or not 0 < codigo < 10**15:
        return None
    if props.get("osm_key") not in (
        "building", "amenity", "shop", "office", "tourism", "leisure",
        "railway", "public_transport", "healthcare", "aeroway", "historic",
    ):
        return None
    return f"{tipo}{codigo}"


def entrada_permitida(tags):
    return (tags.get("entrance") in ("main", "yes", "secondary", "staircase")
            and tags.get("access") in (None, "yes", "public", "permissive", "customers")
            and tags.get("foot") in (None, "yes", "designated", "permissive", "customers")
            and tags.get("locked") not in ("yes", "true")
            and tags.get("emergency") != "yes"
            and not tags.get("access:conditional"))


def extrair(dados):
    if not isinstance(dados, dict) or dados.get("remark") or not isinstance(dados.get("elements"), list):
        raise HTTPException(503, "O mapa não concluiu a consulta de entradas.")
    entradas = {}
    for item in dados["elements"]:
        if not isinstance(item, dict) or item.get("type") != "node":
            continue
        tags = item.get("tags")
        if isinstance(tags, dict) and "entrance" not in tags and tags.get("barrier") == "gate":
            tags = {**tags, "entrance": "yes"}
        lat, lon, codigo = item.get("lat"), item.get("lon"), item.get("id")
        if not isinstance(tags, dict) or not entrada_permitida(tags) or type(codigo) is not int:
            continue
        if not all(type(v) in (float, int) and math.isfinite(v) for v in (lat, lon)):
            continue
        if not (-24.2 <= lat <= -23 and -47.4 <= lon <= -45.8):
            continue
        tipo = tags["entrance"]
        titulo = {"main": "Entrada principal", "secondary": "Entrada secundária",
                  "staircase": "Entrada com escada"}.get(tipo, "Entrada")
        if tags.get("barrier") == "gate" and tipo == "yes":
            titulo = "Portão"
        partes = [titulo]
        for campo in ("ref", "name", "addr:street", "addr:housenumber"):
            valor = tags.get(campo)
            if isinstance(valor, str) and valor.strip() and valor not in partes:
                partes.append(valor.strip()[:100])
        if tags.get("wheelchair") == "no":
            partes.append("indicada como inadequada para cadeira de rodas")
        entradas[codigo] = {"id": codigo, "nome": " · ".join(partes), "lat": lat, "lon": lon,
                            "fonte": "© OpenStreetMap contributors"}
    saida = sorted(entradas.values(), key=lambda e: (not e["nome"].startswith("Entrada principal"), e["nome"], e["id"]))
    nomes = [e["nome"] for e in saida]
    for e in saida:
        if nomes.count(e["nome"]) > 1 or e["nome"] in ("Entrada", "Portão"):
            e["nome"] += f' ({e["lat"]:.6f}, {e["lon"]:.6f})'
    return saida


@lru_cache(maxsize=128)
def _consultar(ref, intervalo, http):
    global _ultima
    codigo = int(ref[1:])
    objeto = (f"way({codigo});" if ref[0] == "W" else
              f'rel({codigo})["type"="multipolygon"];way(r:"outer");')
    consulta = '[out:json][timeout:8];' + objeto + '(node(w)["entrance"];node(w)["barrier"="gate"];);out body;'
    with _lock:
        if time.monotonic() - _ultima < 1.2:
            raise HTTPException(429, "Aguarde um instante para consultar outras entradas.")
        _ultima = time.monotonic()
    return extrair(http(URL + "?" + urlencode({"data": consulta})))


def consultar(ref, http):
    return _consultar(ref, int(time.monotonic() // 900), http)
