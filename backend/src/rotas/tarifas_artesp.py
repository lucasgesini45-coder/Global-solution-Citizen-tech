"""Catálogo auditável de tarifas autorizadas ARTESP (RMSP).

Não inferir a seção, integração, modalidade de pagamento ou benefício.
"""
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo
import json
import re

SP = ZoneInfo("America/Sao_Paulo")
ARQUIVO = Path(__file__).resolve().parents[2] / "data" / "tarifas_artesp_rmsp.json"


@lru_cache(maxsize=1)
def catalogo():
    return json.loads(ARQUIVO.read_text(encoding="utf-8"))


def eh_artesp(etapa):
    return etapa.get("modal") == "BUS" and str(etapa.get("operador") or "").strip().casefold() == "artesp"


def referencia_artesp(etapa, hoje=None):
    if not eh_artesp(etapa):
        return None
    codigo = str(etapa.get("route_short_name") or "").strip().upper()
    if not re.fullmatch(r"[0-9]{3}[A-Z0-9]*", codigo):
        return None
    if str(etapa.get("route_id") or "").casefold() != ("br-ARTESP_" + codigo).casefold():
        return None
    if urlparse(str(etapa.get("agency_url") or "")).hostname not in {"artesp.sp.gov.br","www.artesp.sp.gov.br"}:
        return None
    c = catalogo()
    hoje = hoje or datetime.now(SP).date()
    inicio, fim = date.fromisoformat(c["data_inicio_aplicacao"]), date.fromisoformat(c["revisar_ate"])
    try:
        horario = datetime.fromisoformat(etapa.get("embarque") or "")
        if horario.tzinfo is None:
            return None
        dia = horario.astimezone(SP).date()
    except (ValueError, TypeError):
        return None
    if not inicio <= dia <= fim or not inicio <= hoje <= fim:
        return None
    linha = c["linhas"].get(codigo)
    if not linha:
        return None
    return {**linha, "linha":codigo, "regiao":c["regiao"], "verificado_em":c["verificado_em"],
            "tipo":"tarifa_autorizada_integral", "revisar_ate":c["revisar_ate"]}
