"""Smoke test da publicação real. Sem dados pessoais ou consentimento de histórico."""
import json
import os
import re
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin, urlsplit

BASE = os.environ.get("CITIZEN_PRODUCTION_URL", "https://citizen-tech-mobilidade.onrender.com").rstrip("/")
RESULTADOS = []
def requisitar(path, payload=None, timeout=75):
    headers = {"Accept": "application/json, text/html, */*", "User-Agent": "CitizenTech-Production-Smoke/1.0"}
    body = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = Request(BASE + path, data=body, headers=headers)
    try:
        with urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.headers, resp.read(20_000_000)
    except HTTPError as exc:
        return exc.code, exc.headers, exc.read(1_000_000)

def dados(path, payload=None, esperado=200):
    status, _, body = requisitar(path, payload)
    assert status == esperado, f"{path}: HTTP {status}, esperado {esperado}"
    return json.loads(body)

def verificar(nome, fn):
    inicio = time.monotonic()
    try:
        detalhe = fn()
        RESULTADOS.append({"teste": nome, "status": "PASS", "segundos": round(time.monotonic()-inicio, 2), "detalhe": detalhe})
        print("PASS", nome, detalhe, flush=True)
    except Exception as exc:
        RESULTADOS.append({"teste": nome, "status": "FAIL", "segundos": round(time.monotonic()-inicio, 2), "detalhe": str(exc)[:250]})
        print("FAIL", nome, str(exc)[:250], flush=True)

def saude(max_tentativas=8, intervalo=10, timeout=15, dormir=time.sleep):
    """Repetir somente falhas transitórias durante a inicialização.
    Limite de 8 consultas, 15 s por consulta, 10 s entre consultas.
    Não repetir contrato inválido, autenticação ou outras falhas definitivas.
    """
    transitorias = {502, 503, 504}
    inicio = time.monotonic()
    ocorrencias = []
    for tentativa in range(1, max_tentativas + 1):
        try:
            status, _, body = requisitar("/health", timeout=timeout)
        except (URLError, TimeoutError, ConnectionError) as exc:
            # Erros de certificado não são inicialização a frio.
            import ssl
            if isinstance(exc, URLError) and isinstance(exc.reason, ssl.SSLError):
                raise
            ocorrencias.append(type(exc).__name__)
        else:
            if status == 200:
                assert json.loads(body) == {"status": "ok"}, "Contrato /health inválido"
                return {"http": 200, "tentativas": tentativa,
                        "ocorrencias": ocorrencias,
                        "segundos": round(time.monotonic()-inicio, 2)}
            assert status in transitorias, f"/health: HTTP {status}, falha não transitória"
            ocorrencias.append(f"HTTP {status}")
        print(f"Inicialização/indisponibilidade: tentativa {tentativa}/{max_tentativas}: {ocorrencias[-1]}", flush=True)
        if tentativa < max_tentativas:
            dormir(intervalo)
    raise RuntimeError(f"/health indisponível após {max_tentativas} tentativas: {', '.join(ocorrencias)}")

def frontend():
    for path in ("/", "/projeto"):
        status, headers, body = requisitar(path)
        assert status == 200 and "text/html" in headers.get("Content-Type", ""), f"{path}: {status}"
        html = body.decode("utf-8")
        assets = re.findall(r'<script[^>]+src=["\']([^"\']+\.js(?:\?[^"\']*)?)["\']', html, flags=re.I)
        assert assets, "Nenhum bundle JS encontrado"
        for asset in assets[:5]:
            url = urlsplit(urljoin(BASE + "/", asset))
            assert url.netloc == urlsplit(BASE).netloc, "Bundle fora do domínio"
            st, h, b = requisitar(url.path + ("?" + url.query if url.query else ""))
            assert st == 200 and len(b) > 100, f"Bundle HTTP {st}"
    return "Home, /projeto e bundles JavaScript disponíveis"

def contrato():
    paths = dados("/openapi.json")["paths"]
    esperados = {"/health":"get","/enderecos/sugestoes":"get","/rotas/reais":"post","/horarios/onibus":"post","/agente/conversar":"post","/acessibilidade/avaliar":"post","/agente/historico/status":"get","/agente/historico/apagar":"post","/agente/historico/consultar":"post"}
    for p, metodo in esperados.items():
        assert metodo in paths.get(p, {}), f"Contrato ausente: {metodo} {p}"
    return f"{len(esperados)} endpoints confirmados no OpenAPI"

def historico():
    d = dados("/agente/historico/status")
    assert isinstance(d.get("disponivel"), bool)
    assert d.get("retencao_dias") == 30
    return {"disponivel":d["disponivel"],"retencao_dias":30,"gravação_testada":False}

def chat():
    d = dados("/agente/conversar", {"pergunta":"O app guarda minhas perguntas?","consentimento_historico":False})
    assert "30 dias" in d["resposta"] and "Sem consentimento" in d["resposta"]
    assert d["historico"]["status"] == "desativado"
    return "Política de privacidade e ausência de consentimento respeitadas"

ORIGEM = {"lat":-23.5505,"lon":-46.6333}
DESTINO = {"lat":-23.5614,"lon":-46.6559}
def acesso():
    d = dados("/rotas/reais", {"origem":ORIGEM,"destino":DESTINO,"modal":"todos","evitar_escadas":True}, 409)
    assert "Nenhuma rota foi recomendada" in d["detail"]
    assert "trajeto" not in d
    x = dados("/acessibilidade/avaliar", {"trechos":[{"id":"1","descricao":"Trecho de teste","passagem_sem_degraus":None}],"precisa_sem_degraus":True})
    assert x["status"] == "NAO_VERIFICADA" and x["verificacao_em_campo"] is False
    y = dados("/agente/conversar", {"pergunta":"Como chegar sem degraus?","origem":ORIGEM,"destino":DESTINO,"modal":"todos","evitar_escadas":True,"consentimento_historico":False})
    assert y["origem_resposta"] == "acessibilidade_nao_confirmada" and y["rota"] is None
    return "API e chat não recomendam rota sem comprovação"

def geocodificar():
    d = dados("/enderecos/sugestoes?" + urlencode({"q":"Terminal Santo Amaro"}))
    assert d["resultados"], "Nenhum ponto encontrado"
    assert d.get("modo") in ("photon","photon_alternativo","catalogo_local")
    return {"modo":d["modo"],"quantidade":len(d["resultados"])}

def rota():
    d = dados("/rotas/reais", {"origem":ORIGEM,"destino":DESTINO,"modal":"todos","evitar_escadas":False})
    assert d["tempo_min"] >= 0 and d["alternativas"]
    assert d["seguranca"]["status"] == "nao_verificada"
    assert d["acessibilidade"]["status"] == "NAO_VERIFICADA"
    assert any(a.get("trechos") for a in d["alternativas"])
    return {"fonte":d.get("fonte"),"alternativas":len(d["alternativas"]),"tarifa_status":d.get("tarifa",{}).get("status")}

def horarios():
    # Contrato de entrada, não afirma existência de dados ao vivo.
    d = dados("/horarios/onibus", {}, 422)
    assert d.get("detail")
    return "Validação de entrada HTTP 422 (horários reais cobertos pela CI integrada)"

CENARIOS = (("health",saude),("frontend",frontend),("contrato",contrato),("historico",historico),("chat",chat),("acessibilidade",acesso),("geocodificacao",geocodificar),("rota_real",rota),("horarios_contrato",horarios))


def main(cenarios=CENARIOS, destino="smoke-producao.json"):
    RESULTADOS.clear()
    for nome, fn in cenarios:
        if RESULTADOS and RESULTADOS[0]["teste"] == "health" and RESULTADOS[0]["status"] == "FAIL":
            RESULTADOS.append({"teste": nome, "status": "SKIP", "segundos": 0, "detalhe": "API indisponível; cenário não executado"})
            continue
        verificar(nome, fn)
    with open(destino,"w",encoding="utf-8") as f:
        json.dump(RESULTADOS,f,ensure_ascii=False,indent=2)
    return 1 if any(r["status"]=="FAIL" for r in RESULTADOS) else 0


if __name__ == "__main__":
    raise SystemExit(main())
