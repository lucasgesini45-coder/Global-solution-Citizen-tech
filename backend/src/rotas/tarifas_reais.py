"""Tarifas oficiais: catálogo conservador, independente da rede acadêmica."""
from datetime import date, datetime
from zoneinfo import ZoneInfo
import unicodedata
import re
from urllib.parse import urlparse
from .tarifas_artesp import eh_artesp, referencia_artesp

FONTE = "https://www.sptrans.com.br/tarifas"
INICIO = date(2026, 1, 6)
VERIFICADO = date(2026, 12, 7)
# Limite operacional de revisão, não data oficial de término da tarifa.
REVISAR = date(2026, 12, 31)
SP = ZoneInfo("America/Sao_Paulo")
VALORES = {"comum": (530, 540, 938), "vale_transporte": (582, 592, 1132),
           "estudante": (265, 270, 535)}


def normalizar(valor):
    return unicodedata.normalize("NFKD", str(valor or "")).encode(
        "ascii", "ignore").decode().strip().casefold()


def sistema(etapa):
    nome = normalizar(etapa.get("operador"))
    modo = etapa.get("modal")
    if modo == "BUS" and nome == "sptrans":
        return "onibus"
    # O feed municipal também publica linhas ferroviárias sob agencyName SPTRANS.
    # Reconhecer o sistema tarifário, não inferir a concessionária real.
    codigo = normalizar(etapa.get("route_short_name"))
    rid = normalizar(etapa.get("route_id"))
    host = urlparse(str(etapa.get("agency_url") or "")).hostname
    if nome == "sptrans" and host in {"www.sptrans.com.br", "sptrans.com.br"} and rid == "br-sao-paulo_" + codigo:
        if modo in {"SUBWAY", "METRO"} and re.fullmatch(r"metro l(?:0?[1-5]|15|17)", codigo):
            return "trilhos"
        if modo in {"SUBURBAN", "REGIONAL_RAIL", "RAIL"} and re.fullmatch(r"cptm l(?:0?[7-9]|1[0-3])", codigo):
            return "trilhos"
    if modo in {"SUBWAY", "SUBURBAN", "REGIONAL_RAIL", "RAIL", "METRO"} and nome in {
        "metro de sao paulo", "companhia do metropolitano de sao paulo", "cptm",
        "companhia paulista de trens metropolitanos", "viaquatro", "viamobilidade"
    }:
        return "trilhos"
    return None


def calcular_tarifa_real(etapas, pagamento=None, perfil="comum", elegivel=False):
    def resposta(status, total=None, motivo=None, parcial=None):
        return {"status": status, "total_centavos": total, "parcial_centavos": parcial,
                "moeda": "BRL", "pagamento": pagamento, "perfil": perfil,
                "fonte": FONTE if total is not None and embarques else None,
                "verificado_em": VERIFICADO.isoformat() if total is not None and embarques else None,
                "motivo": motivo}

    embarques = [e for e in etapas if e.get("modal") != "WALK"]
    if etapas and not embarques:
        return resposta("confirmada", 0, "Sem embarques.")
    if not embarques:
        return resposta("indisponivel", motivo="Etapas ausentes.")
    if any(eh_artesp(e) for e in embarques):
        referencias = [r for e in embarques if (r := referencia_artesp(e, datetime.now(SP).date())) is not None]
        # Uma referência individual não é o total da viagem. Não presumir
        # desconto, seção, uso do Bilhete Único ou soma de integrações.
        if (len(embarques) == len(referencias) == 1 and pagamento == "top"
                and perfil == "comum" and referencias[0]["sem_secao_identificada"]
                and referencias[0]["servico"] == "comum"):
            ref = referencias[0]
            return {**resposta("confirmada", ref["centavos"], "Tarifa autorizada integral da linha, com TOP comum e início de nova cadeia."),
                    "fonte": ref["fonte_url"], "verificado_em": ref["verificado_em"],
                    "referencias_artesp": referencias}
        motivo = ("Tarifas integrais de referência disponíveis por linha; pagamento, seção, serviço ou integração não confirmados."
                  if referencias else "Linha ARTESP sem tarifa vigente e identificação verificada.")
        return {**resposta("parcial" if referencias else "indisponivel", motivo=motivo),
                "referencias_artesp": referencias}
    tipos = [sistema(e) for e in embarques]
    if None in tipos:
        return resposta("indisponivel", motivo="Operador ou modalidade sem regra verificada.")
    horarios = []
    for e in embarques:
        try:
            h = datetime.fromisoformat(e.get("embarque") or "")
            if h.tzinfo is None:
                raise ValueError()
            horarios.append(h.astimezone(SP))
        except (ValueError, TypeError):
            return resposta("indisponivel", motivo="Horário de embarque não confirmado.")
    dias = {h.date() for h in horarios}
    if len(dias) != 1 or any(not INICIO <= d <= REVISAR for d in dias) or datetime.now(SP).date() > REVISAR:
        return resposta("indisponivel", motivo="Catálogo fora da janela de revisão ou viagem entre datas.")
    if horarios != sorted(horarios):
        return resposta("indisponivel", motivo="Embarques fora de ordem.")
    dia = horarios[0].date()
    gratuito = dia.weekday() == 6 or (dia.month, dia.day) in {(1, 1), (1, 25), (12, 25)}
    if gratuito and all(t == "onibus" for t in tipos):
        return resposta("confirmada", 0, "Tarifa zero municipal.")
    if gratuito and "onibus" in tipos:
        return resposta("indisponivel", motivo="Integração em dia de gratuidade não implementada.")
    if perfil not in VALORES or (perfil != "comum" and not elegivel):
        return resposta("indisponivel", motivo="Perfil sem regra ou elegibilidade declarada.")
    if pagamento == "dinheiro" and perfil == "comum" and all(t == "onibus" for t in tipos):
        return resposta("confirmada", 530 * len(tipos), "Pagamento em dinheiro por embarque.")
    if pagamento != "bilhete_unico":
        return resposta("indisponivel", motivo="Forma de pagamento sem regra verificada.")
    onibus, trilhos, integrada = VALORES[perfil]
    if len(tipos) == 1:
        return resposta("confirmada", onibus if tipos[0] == "onibus" else trilhos,
                        "Tarifa unitária; pressupõe crédito vigente e ausência de integração anterior.")
    if tipos.count("trilhos") > 1:
        return resposta("indisponivel", motivo="Transferência ferroviária sem confirmação de área paga.")
    linhas = [e.get("linha") for e,t in zip(embarques,tipos) if t == "onibus"]
    if any(not l for l in linhas) or len(set(linhas)) != len(linhas):
        return resposta("indisponivel", motivo="Linhas distintas não comprovadas.")
    janela = (horarios[-1] - horarios[0]).total_seconds()
    limite = {"comum": 4, "vale_transporte": 2, "estudante": 4}[perfil]
    if all(t == "onibus" for t in tipos) and len(tipos) <= limite and janela < (7200 if perfil == "estudante" else 10800):
        return resposta("confirmada", onibus, "Integração municipal dentro da janela.")
    if perfil == "estudante" and tipos.count("trilhos") == 1 and 1 <= len(linhas) <= 3 and janela < 7200:
        return resposta("confirmada", integrada, "Integração estudantil dentro da janela de duas horas.")
    if perfil in {"comum", "vale_transporte"} and tipos.count("trilhos") == 1 and tipos[0] == "onibus":
        limite_bus = 3 if perfil == "comum" else 1
        if len(linhas) <= limite_bus and janela < 10800 and (horarios[tipos.index("trilhos")] - horarios[0]).total_seconds() < 7200:
            # Tarifas especiais de madrugada não são calculadas nesta versão.
            if horarios[tipos.index("trilhos")].hour < 7:
                return resposta("indisponivel", motivo="Possível tarifa madrugador.")
            return resposta("confirmada", integrada, "Integração municipal e ferroviária.")
    return resposta("indisponivel", motivo="Combinação de integrações não homologada.")
