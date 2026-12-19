"""Cenários de pagamento para ônibus municipais, sem presumir perfil do passageiro."""
import json
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo
from .estimativa_trilhos import MODOS, estimar_trilhos

REGRAS = Path(__file__).resolve().parents[1] / "data" / "tarifas_sptrans.json"
FUSO = ZoneInfo("America/Sao_Paulo")


def estimar_tarifas(viagem, *, hoje=None):
    regras = json.loads(REGRAS.read_text(encoding="utf-8"))
    hoje = hoje or datetime.now(FUSO).date()
    saida = {"status": "indisponivel", "cenarios": [], "fonte": regras["fonte"],
             "versao": regras["versao"], "consultada_em": regras["consultada_em"],
             "aviso": "Estimativa disponível somente para viagens com ônibus municipais SPTrans identificados."}
    if not date.fromisoformat(regras["consultada_em"]) <= hoje <= date.fromisoformat(regras["revisar_apos"]):
        saida["aviso"] = "A tabela tarifária precisa de nova conferência."
        return saida
    legs = viagem.get("legs")
    if not isinstance(legs, list) or not legs or any(not isinstance(l, dict) for l in legs):
        return saida
    if any(l.get("mode") in MODOS for l in legs):
        return estimar_trilhos(viagem, regras, hoje)
    pagos = []
    for leg in legs:
        if leg.get("mode") == "WALK":
            continue
        try:
            host = urlsplit(leg.get("agencyUrl") or "").hostname
        except ValueError:
            return saida
        if leg.get("mode") != "BUS" or host not in ("sptrans.com.br", "www.sptrans.com.br"):
            return saida
        nome = str(leg.get("agencyName") or "").strip().upper()
        if nome != "SPTRANS":
            return saida
        try:
            inicio = datetime.fromisoformat(leg["startTime"].replace("Z", "+00:00"))
            fim = datetime.fromisoformat(leg["endTime"].replace("Z", "+00:00"))
            if inicio.utcoffset() is None or fim.utcoffset() is None or fim <= inicio:
                raise ValueError()
            inicio, fim = inicio.astimezone(FUSO), fim.astimezone(FUSO)
        except (ValueError, KeyError, AttributeError, TypeError):
            saida["aviso"] = "Horários insuficientes para estimar as integrações."
            return saida
        if pagos and inicio < pagos[-1][1]:
            return saida
        if not date.fromisoformat(regras["vigencia_inicio"]) <= inicio.date() <= date.fromisoformat(regras["revisar_apos"]):
            return saida
        pagos.append((inicio, fim, leg.get("routeId"), leg.get("tripId")))
    if not pagos:
        return saida
    gratuidades = {
        p[0].date().weekday() == 6 or p[0].strftime("%m-%d") in regras["dias_gratuitos"]
        for p in pagos
    }
    if len(gratuidades) != 1:
        saida["aviso"] = "A viagem cruza o início ou o fim de um dia gratuito. A integração precisa de conferência."
        return saida
    ids = [p[3] for p in pagos if isinstance(p[3], str) and p[3].strip()]
    if len(ids) != len(set(ids)):
        saida["aviso"] = "Uma viagem aparece repetida. Não foi possível confirmar o número de embarques."
        return saida
    gratis = gratuidades.pop()
    dinheiro = 0 if gratis else len(pagos) * regras["centavos_onibus"]
    cenarios = [{"pagamento": "Dinheiro", "centavos": dinheiro}]
    total, inicio_janela, linhas, viagens = 0, None, set(), set()
    for inicio, fim, linha, viagem_id in pagos:
        if gratis:
            break
        if not isinstance(linha, str) or not linha.strip() or not isinstance(viagem_id, str) or not viagem_id.strip():
            total = None
            break
        if viagem_id in viagens:
            total = None
            break
        viagens.add(viagem_id)
        if inicio_janela is None or (inicio-inicio_janela).total_seconds() > regras["janela_segundos"] or len(linhas) >= regras["max_embarques"]:
            inicio_janela, linhas = inicio, set()
            total += regras["centavos_onibus"]
        if linha in linhas:
            total = None
            break
        linhas.add(linha)
    if total is not None:
        cenarios.insert(0, {"pagamento": "Bilhete Único comum", "centavos": total})
    saida.update(status="estimativa", cenarios=cenarios,
                 aviso=("Gratuidade municipal prevista para a data dos embarques." if gratis else
                        "Bilhete Único com crédito comum, sem viagem anterior na integração. "
                        "Não inclui vale-transporte, estudante, passes, gratuidades pessoais ou créditos antigos.")
                       + (" Integração do Bilhete Único não calculada por identificação insuficiente ou linha repetida." if total is None else "")
                       + " Horários e regras podem mudar. Confira com a SPTrans.")
    return saida
