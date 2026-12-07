"""Tarifas oficiais: catálogo conservador, independente da rede acadêmica."""
from datetime import date, datetime
from zoneinfo import ZoneInfo
import unicodedata
import re
from urllib.parse import urlparse
from .tarifas_artesp import eh_artesp, referencia_artesp
from .integracoes_artesp import avaliar_integracao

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


# Identificação pública da linha, separada da agência que publica o GTFS.
# Escopo: linhas observadas nos cenários auditados; não atribuir as demais.
OPERADORES_FERROVIARIOS = {
    1: ("Metrô de São Paulo", "https://www.metro.sp.gov.br/sua-viagem/linhas-estacoes/linha-1-azul/"),
    2: ("Metrô de São Paulo", "https://www.metro.sp.gov.br/sua-viagem/linhas-estacoes/"),
    4: ("ViaQuatro", "https://trilhos.motiva.com.br/linha-4-amarela/estacoes/pinheiros/"),
    5: ("ViaMobilidade", "https://trilhos.motiva.com.br/linha-5-lilas/estacoes/santa-cruz/"),
    8: ("ViaMobilidade", "https://trilhos.motiva.com.br/viamobilidade8e9/duvidas-frequentes/"),
    9: ("ViaMobilidade", "https://trilhos.motiva.com.br/viamobilidade8e9/duvidas-frequentes/"),
}

def numero_linha_ferroviaria(etapa):
    if sistema(etapa) != "trilhos":
        return None
    m = re.fullmatch(r"(metro|cptm) l0?([1-9]|1[0-7])", normalizar(etapa.get("route_short_name")))
    if not m:
        return None
    if (m[1] == "metro") != (etapa.get("modal") in {"SUBWAY","METRO"}):
        return None
    return int(m[2])

def operador_publicado(etapa, dia):
    if not dia or not VERIFICADO <= dia <= REVISAR:
        return {}
    registro = OPERADORES_FERROVIARIOS.get(numero_linha_ferroviaria(etapa))
    return {"operador_publicado":registro[0],"fonte_operador_publicado":registro[1]} if registro else {}

def estacao(nome):
    return normalizar(nome).removeprefix("estacao ").strip()

TRANSFERENCIAS = (
    (frozenset({1,5}), {"santa cruz","santa cruz metro"}, "Santa Cruz",
     "https://trilhos.motiva.com.br/linha-5-lilas/estacoes/santa-cruz/"),
    (frozenset({4,9}), {"pinheiros","pinheiros metro"}, "Pinheiros",
     "https://trilhos.motiva.com.br/linha-4-amarela/estacoes/pinheiros/"),
)

def transferencia_documentada(a,b):
    par = frozenset({numero_linha_ferroviaria(a),numero_linha_ferroviaria(b)})
    for linhas,nomes,local,fonte in TRANSFERENCIAS:
        if par == linhas and estacao(a.get("para")) in nomes and estacao(b.get("de")) in nomes:
            return {"estacao":local,"fonte_url":fonte}
    return None

def referencia_ferroviaria(embarques, tipos, pagamento, perfil, elegivel, horarios, dia, gratuito):
    indices = [i for i,t in enumerate(tipos) if t=="trilhos"]
    # Só colapsar para cálculo condicional um bloco ferroviário consecutivo.
    if indices != list(range(indices[0],indices[-1]+1)):
        return None
    conexoes = [transferencia_documentada(embarques[i],embarques[j]) for i,j in zip(indices,indices[1:])]
    if not conexoes or not all(conexoes):
        return None
    # A existência da interligação não comprova o acesso pago do passageiro.
    # O cálculo pressupõe permanecer dentro da área paga. Mantém total nulo.
    if not VERIFICADO <= dia <= REVISAR or not VERIFICADO <= datetime.now(SP).date() <= REVISAR:
        return None
    # Evitar deduzir uma nova janela para ônibus após a última linha.
    if indices[-1] != len(tipos)-1 and "onibus" in tipos:
        return None
    reduzidos = [e for i,e in enumerate(embarques) if i not in indices[1:]]
    r = calcular_tarifa_real(reduzidos,pagamento,perfil,elegivel)
    if r["status"] != "confirmada" or r["total_centavos"] is None:
        return None
    locais = ", ".join(c["estacao"] for c in conexoes)
    motivo = f"Tarifa de referência se a transferência em {locais} ocorrer dentro da área paga, sem nova cobrança."
    return {"centavos":r["total_centavos"],"fonte_url":r["fonte"] or FONTE,
            "fontes_adicionais":[c["fonte_url"] for c in conexoes],"condicao":motivo}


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
        tipos_integracao = ["artesp" if eh_artesp(e) else sistema(e) for e in embarques]
        integrada_artesp = avaliar_integracao(embarques, tipos_integracao, referencias, pagamento, perfil, elegivel, datetime.now(SP).date())
        if integrada_artesp is not None:
            return {**resposta(integrada_artesp["status"]), **integrada_artesp}
        if pagamento == "top_bilhete_unico" and perfil=="comum" and len(embarques)==2 and len(referencias)==1 and sorted(t for t in tipos_integracao if t is not None)==["artesp","onibus"]:
            ref=referencias[0]
            # Só referência nominal: dois cartões e dois embarques independentes.
            try:
                hs=[datetime.fromisoformat(e.get("embarque") or "") for e in embarques]
                validos=all(h.tzinfo is not None for h in hs) and hs==sorted(hs) and len({h.astimezone(SP).date() for h in hs})==1
                dia=hs[0].astimezone(SP).date() if validos else None
            except (ValueError,TypeError):
                dia=None
            if (dia and VERIFICADO<=dia<=REVISAR and VERIFICADO<=datetime.now(SP).date()<=REVISAR
                    and ref["servico"]=="comum" and ref["sem_secao_identificada"]):
                municipal=0 if dia.weekday()==6 or (dia.month,dia.day) in {(1,1),(1,25),(12,25)} else VALORES["comum"][0]
                motivo="Referência de pagamentos independentes: TOP no ônibus ARTESP e Bilhete Único no municipal, sem benefício TDI. Não confirma o débito final."
                return {**resposta("parcial",motivo=motivo),
                        "referencias_artesp":referencias,
                        "referencias_integracao":[{"centavos":ref["centavos"]+municipal,"fonte_url":ref["fonte_url"],
                            "fontes_adicionais":[FONTE],"condicao":motivo,
                            "componentes":[{"descricao":"ARTESP / TOP","centavos":ref["centavos"]},
                                           {"descricao":"SPTrans / Bilhete Único","centavos":municipal}]}]}
        # Uma referência individual não é o total da viagem. Não presumir
        # desconto, seção, uso do Bilhete Único ou soma de integrações.
        if (len(embarques) == len(referencias) == 1 and pagamento in {"top","top_bilhete_unico"}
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
    if pagamento == "top_bilhete_unico":
        return {**calcular_tarifa_real(etapas,"bilhete_unico",perfil,elegivel),"pagamento":pagamento}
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
    if (tipos.count("trilhos")>1 and pagamento in {"bilhete_unico","top"}
            and perfil in VALORES and (perfil=="comum" or elegivel)):
        ref=referencia_ferroviaria(embarques,tipos,pagamento,perfil,elegivel,horarios,dia,gratuito)
        if ref:
            return {**resposta("parcial",motivo=ref["condicao"]),"referencias_integracao":[ref]}
    if gratuito and "onibus" in tipos:
        if tipos.count("trilhos")==1 and pagamento=="bilhete_unico" and perfil in VALORES and (perfil=="comum" or elegivel):
            return resposta("confirmada", VALORES[perfil][1], "Ônibus municipais gratuitos; tarifa ferroviária unitária sem desconto de integração.")
        return resposta("indisponivel", motivo="Integração em dia de gratuidade sem condições comprovadas.")
    if perfil not in VALORES or (perfil != "comum" and not elegivel):
        return resposta("indisponivel", motivo="Perfil sem regra ou elegibilidade declarada.")
    if pagamento == "dinheiro" and perfil == "comum" and all(t == "onibus" for t in tipos):
        return resposta("confirmada", 530 * len(tipos), "Pagamento em dinheiro por embarque.")
    if pagamento == "top" and perfil in {"comum", "vale_transporte"} and tipos == ["trilhos"]:
        return {**resposta("confirmada", VALORES[perfil][1], "Tarifa unitária TOP; créditos elegíveis."), "fonte": "https://www.metro.sp.gov.br/sua-viagem/bilhetes-cartoes/"}
    if pagamento not in {"bilhete_unico", "top"}:
        return resposta("indisponivel", motivo="Forma de pagamento sem regra verificada.")
    if pagamento == "top" and (perfil not in {"comum", "vale_transporte"} or not all(t == "trilhos" for t in tipos)):
        return resposta("indisponivel", motivo="TOP não substitui Bilhete Único municipal.")
    onibus, trilhos, integrada = VALORES[perfil]
    if len(tipos) == 1:
        return resposta("confirmada", onibus if tipos[0] == "onibus" else trilhos,
                        "Tarifa unitária; pressupõe crédito vigente e ausência de integração anterior.")
    if tipos.count("trilhos") > 1:
        # A igualdade de nome da estação não prova passagem pela área paga.
        # Exibir uma referência condicionada, nunca um total garantido.
        livres = {"bras","luz","palmeiras-barra funda","palmeiras barra funda","tamanduatei"}
        def estacao(x):
            return normalizar(x).removeprefix("estacao ").strip()
        if all(t == "trilhos" for t in tipos) and all(
            estacao(a.get("para")) == estacao(b.get("de")) in livres
            for a,b in zip(embarques,embarques[1:])):
            motivo = "Tarifa ferroviária única se todas as transferências ocorrerem dentro da área paga das estações identificadas."
            return {**resposta("parcial", motivo=motivo),
                    "referencias_integracao":[{"centavos":trilhos,"fonte_url":"https://www.metro.sp.gov.br/sua-viagem/bilhetes-cartoes/","condicao":motivo}]}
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
    if perfil in {"comum", "vale_transporte"} and tipos.count("trilhos") == 1 :
        limite_bus = 3 if perfil == "comum" else 1
        if len(linhas) <= limite_bus and janela < 10800 and (horarios[tipos.index("trilhos")] - horarios[0]).total_seconds() < 7200:
            # Tarifas especiais de madrugada não são calculadas nesta versão.
            if horarios[tipos.index("trilhos")].hour < 7:
                return resposta("indisponivel", motivo="Possível tarifa madrugador.")
            return resposta("confirmada", integrada, "Integração municipal e ferroviária.")
    return resposta("indisponivel", motivo="Combinação de integrações não homologada.")
