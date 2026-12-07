"""Integrações tarifárias metropolitanas: totais somente quando comprováveis."""
from datetime import datetime, date
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo
import json
import re
import unicodedata

SP = ZoneInfo("America/Sao_Paulo")
ARQUIVO = Path(__file__).resolve().parents[2] / "data" / "integracoes_artesp_rmsp.json"

@lru_cache(maxsize=1)
def catalogo_integracoes():
    return json.loads(ARQUIVO.read_text(encoding="utf-8"))

def normalizar(valor):
    return unicodedata.normalize("NFKD", str(valor or "")).encode("ascii","ignore").decode().strip().casefold()

def horarios_validos(embarques, hoje):
    c = catalogo_integracoes()
    inicio, fim = date.fromisoformat(c["verificado_em"]), date.fromisoformat(c["revisar_ate"])
    if not inicio <= hoje <= fim:
        return None
    try:
        hs = [datetime.fromisoformat(e.get("embarque") or "") for e in embarques]
        if any(h.tzinfo is None for h in hs):
            return None
        hs = [h.astimezone(SP) for h in hs]
    except (TypeError, ValueError):
        return None
    if hs != sorted(hs) or len({h.date() for h in hs}) != 1 or any(not inicio <= h.date() <= fim for h in hs):
        return None
    return hs

def linha5(etapa):
    return etapa.get("modal") in {"SUBWAY","METRO"} and (
        normalizar(etapa.get("route_short_name")) in {"metro l5","metro l05","5","l5"} or
        bool(re.fullmatch(r"linha 5\s*[-–—]\s*lilas", str(etapa.get("linha") or "").casefold().replace("á","a"))))

def avaliar_integracao(embarques, tipos, referencias, pagamento, perfil, elegivel, hoje):
    c = catalogo_integracoes()
    hs = horarios_validos(embarques, hoje)
    if not hs or len(embarques) != 2 or len(referencias) != 1 or tipos.count("artesp") != 1:
        return None
    if perfil not in {"comum","vale_transporte"} or (perfil == "vale_transporte" and not elegivel):
        return None
    ref = referencias[0]
    regra = c["linhas"].get(ref["linha"])
    janela = (hs[1] - hs[0]).total_seconds()
    if not regra or janela > c["janela_segundos"]:
        return None
    ia = tipos.index("artesp")
    outra = embarques[1-ia]
    def resultado(valor, fonte, motivo, confirmado=False):
        return {"status":"confirmada" if confirmado else "parcial", "total_centavos":valor if confirmado else None,
                "motivo":motivo, "fonte":fonte, "verificado_em":c["verificado_em"],
                "referencias_integracao":[{"centavos":valor,"fonte_url":fonte,"condicao":motivo}],
                "referencias_artesp":referencias}
    if tipos[1-ia] == "trilhos" and pagamento == "top":
        # Benefícios especiais exigem comprovação de terminal/validação: não
        # escolher automaticamente entre tarifa geral e especial.
        if linha5(outra) and regra.get("linha5"):
            esp = regra["linha5"]
            return resultado(esp[perfil],regra["fonte"],f"Tarifa especial de referência na Linha 5, condicionada à integração no terminal {esp['terminal']} e validação do benefício.")
        if linha5(outra) and regra.get("especial_pendente"):
            return resultado(regra[perfil],regra["fonte"],"Tarifa geral de referência; condições da integração especial Linha 5 pendentes.")
        if ref.get("servico") != "comum" or ref.get("secoes_centavos"):
            return resultado(regra[perfil],regra["fonte"],"Seção ou tipo de serviço não comprovado.")
        return resultado(regra[perfil],regra["fonte"],"Integração TOP em até 3 horas, uma transferência e créditos elegíveis; pressupõe início de nova cadeia tarifária.",True)
    tdi = c["tdi"]
    if tipos[1-ia] == "onibus" and ref["linha"] == tdi["linha"]:
        codigo = str(outra.get("route_short_name") or outra.get("linha") or "").upper()
        if codigo in tdi["linhas_municipais"]:
            primeiro, segundo = embarques
            local = normalizar(primeiro.get("para")) + " " + normalizar(segundo.get("de"))
            detalhe = "Transferência via Terminal Varginha identificada." if "varginha" in normalizar(primeiro.get("para")) and "varginha" in normalizar(segundo.get("de")) else "Local de transferência não comprovado."
            return resultado(tdi[perfil],tdi["fonte"],"Integração publicada ARTESP/SPTrans; exige TOP e Bilhete Único, validação TDI e linha elegível. "+detalhe)
    return None
