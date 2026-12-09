"""Teste E2E determinístico em Chromium. As respostas são fixtures de contrato,
não consultas reais nem prova de funcionamento de serviços externos."""
import json
import os
import re
import traceback
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from navegacao import abrir_planejador

BASE = os.environ.get("CITIZEN_WEB_URL", "http://127.0.0.1:4173")
PASTA = Path("evidencias-frontend")
PASTA.mkdir(exist_ok=True)
ORIGEM={"nome":"Terminal Rodoviário Embu-Guaçu","lat":-23.83233,"lon":-46.81776,"fonte":"fixture"}
DESTINO={"nome":"Terminal Santo Amaro","lat":-23.654,"lon":-46.706,"fonte":"fixture"}
def rota(tempo,centavos,status,parcial=False):
    pontos=[[-23.83233,-46.81776],[-23.654,-46.706]]
    etapa={"modal":"BUS","linha":"563","de":"Terminal Rodoviário Embu-Guaçu","para":"Terminal Santo Amaro",
           "tempo_min":tempo,"trajeto":pontos,"embarque":"2026-12-07T13:00:00Z","desembarque":"2026-12-07T14:00:00Z",
           "horario_tipo":"programado","operador":"ARTESP","geometria_disponivel":True}
    etapas=[etapa]
    if parcial:
        etapas.append({"modal":"WALK","de":"Pinheiros","para":"Pinheiros Metrô","tempo_min":5,"trajeto":[],
                       "geometria_disponivel":False})
    return {"tipo":"rota_real","fonte":"Fixture de teste de contrato","modal":"todos","tempo_min":tempo,
            "duracao_segundos":tempo*60,"distancia_m":1000,"tarifa_centavos":centavos,
            "tarifa":{"status":status,"motivo":"Tarifa condicionada à área paga." if parcial else "Regra de teste.",
                      "referencias_integracao":[{"centavos":1070,"condicao":"TOP e Bilhete Único sem TDI",
                       "fonte_url":"https://www.sptrans.com.br/tarifas"}] if parcial else []},
            "seguranca":{"status":"nao_verificada"},"trajeto":[] if parcial else pontos,
            "etapas":etapas,"trechos":[etapa],"geometria_completa":not parcial,
            "caminhada_m":None if parcial else 200,"baldeacoes":1 if parcial else 0,
            "partida":"2026-12-07T13:00:00Z","chegada":"2026-12-07T14:00:00Z",
            "classificacoes":["mais_rapido"] if parcial else ["mais_economico"],"aviso":"Fixture"}
def executar(browser, nome, viewport):
    page=browser.new_page(viewport=viewport, locale="pt-BR",timezone_id="UTC")
    erros=[]; pedidos=[]; pendentes=[]; estado={"modo":"ok"}
    page.on("pageerror",lambda e:erros.append(str(e)))
    # Falha de mapa simulada deliberadamente; a interface deve continuar utilizável.
    page.route("https://unpkg.com/**",lambda r:r.abort())
    def api(r):
        req=r.request
        headers={"Access-Control-Allow-Origin":"*","Access-Control-Allow-Headers":"content-type",
                 "Access-Control-Allow-Methods":"GET,POST,OPTIONS"}
        if req.method=="OPTIONS":
            r.fulfill(status=204,headers=headers);return
        if "/enderecos/sugestoes" in req.url:
            if "Rua%20Teste" in req.url or "Rua+Teste" in req.url:
                r.fulfill(json={"resultados":[{"nome":"Rua Teste, São Paulo","lat":-23.55,"lon":-46.64,"fonte":"fixture","precisao":"referencia_aproximada","numero_solicitado":"270","numero_encontrado":None}]},headers=headers);return
            ponto=ORIGEM if "Embu" in req.url else DESTINO
            r.fulfill(json={"resultados":[ponto]},headers=headers);return
        if "/agente/historico/status" in req.url:
            r.fulfill(json={"disponivel":False,"retencao_dias":30},headers=headers);return
        pedidos.append(req.post_data_json)
        if pedidos[-1] and pedidos[-1].get("evitar_escadas"):
            r.fulfill(status=409,json={"detail":"Não foi possível confirmar um percurso sem degraus. Nenhuma rota foi recomendada."},headers=headers);return
        if estado["modo"]=="atrasado":
            pendentes.append(r);return
        if estado["modo"]=="erro":
            r.fulfill(status=503,json={"detail":"Provedor indisponível no teste"},headers=headers);return
        if estado["modo"]=="invalido":
            r.fulfill(json={"erro":"formato inválido"},headers=headers);return
        opcoes=[rota(25,None,"parcial",True),rota(45,720,"confirmada"),rota(35,540,"confirmada"),rota(60,None,"indisponivel")]
        r.fulfill(json={**opcoes[0],"alternativas":opcoes},headers=headers)
    page.route("http://127.0.0.1:8000/**",api)
    try:
        buscar=abrir_planejador(page, BASE)
        page.screenshot(path=str(PASTA/f"{nome}-01-inicial.png"),full_page=True)
        buscar.click()
        expect(page.get_by_text("Selecione um endereço sugerido nos dois campos",exact=False)).to_be_visible()
        campo=page.get_by_label("ORIGEM",exact=True)
        campo.fill("Rua Teste 270")
        aproximado=page.get_by_role("button",name="Selecionar Rua Teste, São Paulo")
        expect(aproximado).to_be_visible(timeout=15000)
        expect(page.get_by_text("Número não localizado. Referência aproximada da via.",exact=True)).to_be_visible()
        campo.fill("Embu-Guaçu")
        expect(aproximado).to_have_count(0)
        page.get_by_role("button",name="Selecionar "+ORIGEM["nome"]).click(timeout=15000)
        page.get_by_label("DESTINO",exact=True).fill("Santo Amaro")
        page.get_by_role("button",name="Selecionar "+DESTINO["nome"]).click(timeout=15000)
        page.get_by_role("button",name="TOP + Bilhete Único",exact=True).click()
        buscar.click()
        detalhe=page.get_by_test_id("detalhe-trajeto")
        expect(detalhe).to_be_visible(timeout=20000)
        expect(detalhe.get_by_text("Tarifa parcial / condicionada",exact=True)).to_be_visible()
        expect(detalhe.get_by_text("Valor de referência · R$ 10,70",exact=True)).to_be_visible()
        expect(detalhe.get_by_text("Horários de Brasília",exact=False)).to_be_visible()
        expect(detalhe.get_by_text("Partida: 07/12",exact=False).first).to_contain_text("10:00")
        expect(page.get_by_text("Mapa parcial:",exact=False)).to_be_visible()
        assert pedidos[-1]["pagamento"]=="top_bilhete_unico"
        print(f"PASS {nome}: pesquisa, dois cartões, tarifa condicionada e horários",flush=True)
        detalhe.scroll_into_view_if_needed()
        page.screenshot(path=str(PASTA/f"{nome}-02-referencia.png"),full_page=True)
        page.get_by_role("button",name="Menor tarifa confirmada",exact=True).click()
        alternativas=page.get_by_role("button",name=re.compile(r"^Alternativa \d+ ·"))
        expect(alternativas.first).to_contain_text("Alternativa 3")
        expect(alternativas.nth(1)).to_contain_text("Alternativa 2")
        page.get_by_role("button",name="Ver todas as 4 alternativas").click()
        expect(alternativas).to_have_count(4)
        alternativas.first.click()
        expect(detalhe.get_by_text("R$ 5,40",exact=True)).to_be_visible()
        expect(detalhe.get_by_text("Alternativa selecionada 3",exact=False)).to_be_visible()
        print(f"PASS {nome}: ordenação e seleção de alternativa",flush=True)
        detalhe.scroll_into_view_if_needed()
        page.screenshot(path=str(PASTA/f"{nome}-03-confirmada.png"),full_page=True)
        sem_escadas=page.get_by_role("checkbox",name="Preciso de percurso sem escadas")
        expect(sem_escadas).to_have_js_property("tagName", "BUTTON")
        expect(sem_escadas).not_to_be_checked()
        sem_escadas.focus()
        expect(sem_escadas).to_be_focused()
        expect(sem_escadas).to_have_css("outline-width", "3px")
        sem_escadas.press("Space")
        expect(sem_escadas).to_be_checked()
        expect(detalhe).to_have_count(0)
        buscar.click()
        expect(page.get_by_role("alert").filter(has_text="Nenhuma rota foi recomendada.")).to_be_visible()
        assert pedidos[-1]["evitar_escadas"] is True
        expect(detalhe).to_have_count(0)
        # Enter usa a ativação nativa do botão HTML.
        sem_escadas.press("Enter")
        expect(sem_escadas).not_to_be_checked()
        # Repetição de tecla não deve alternar várias vezes; só ativa ao soltar.
        sem_escadas.focus()
        page.keyboard.down("Space")
        page.keyboard.down("Space")
        expect(sem_escadas).not_to_be_checked()
        page.keyboard.up("Space")
        expect(sem_escadas).to_be_checked()
        # Clique continua pelo mesmo onClick nativo.
        sem_escadas.click()
        expect(sem_escadas).not_to_be_checked()
        print(f"PASS {nome}: exigência sem escadas, Espaço, Enter, repetição, clique e alerta",flush=True)
        menos_caminhada=page.get_by_role("checkbox",name="Priorizar menos caminhada")
        expect(menos_caminhada).not_to_be_checked()
        menos_caminhada.press("Space")
        expect(menos_caminhada).to_be_checked()
        # Se o foco mudar antes de soltar Espaço, não alternar o estado.
        sem_escadas.focus()
        page.keyboard.down("Space")
        menos_caminhada.focus()
        page.keyboard.up("Space")
        expect(sem_escadas).not_to_be_checked()
        expect(menos_caminhada).to_be_checked()
        consentimento=page.get_by_role("checkbox",name="Autorizar histórico por 30 dias")
        expect(consentimento).to_be_disabled()
        expect(consentimento).not_to_be_checked()
        expect(detalhe).to_have_count(0)
        estado["modo"]="atrasado"
        buscar.click()
        expect(page.get_by_text("Calculando...",exact=True)).to_be_visible()
        # Confirmar que a requisição foi interceptada antes de invalidá-la.
        for _ in range(30):
            if pendentes:
                break
            page.wait_for_timeout(100)
        assert pendentes, "A consulta atrasada não chegou ao interceptador"
        page.get_by_role("button",name="Ônibus",exact=True).click()
        expect(buscar).to_be_visible()
        # A pesquisa anterior já foi invalidada; completar o request antigo
        # quando o navegador ainda o aceitar não pode restaurar seus resultados.
        if pendentes:
            try:
                pendentes[0].fulfill(json=rota(99,999,"confirmada"),headers={"Access-Control-Allow-Origin":"*"})
            except Exception:
                pass
        expect(detalhe).to_have_count(0)
        print(f"PASS {nome}: cancelamento de consulta desatualizada",flush=True)
        estado["modo"]="erro"
        buscar.click()
        expect(page.get_by_text("Provedor indisponível no teste",exact=True)).to_be_visible()
        assert pedidos[-1]["priorizar_menos_caminhada"] is True
        assert pedidos[-1]["modal"]=="onibus"
        estado["modo"]="invalido"
        buscar.click()
        expect(page.get_by_text("O serviço retornou um trajeto em formato inválido.",exact=True)).to_be_visible()
        page.get_by_label("Inverter origem e destino").click()
        expect(page.get_by_label("ORIGEM",exact=True)).to_have_value(DESTINO["nome"])
        expect(page.get_by_label("DESTINO",exact=True)).to_have_value(ORIGEM["nome"])
        aba_horarios=page.get_by_role("tab",name="Horários dos ônibus")
        aba_horarios.press("Enter")
        expect(aba_horarios).to_have_attribute("aria-selected","true")
        aba_planejar=page.get_by_role("tab",name="Planejar trajeto")
        aba_planejar.press("Space")
        expect(aba_planejar).to_have_attribute("aria-selected","true")
        assert not erros,erros
        largura=page.evaluate("({scroll:document.documentElement.scrollWidth,client:document.documentElement.clientWidth})")
        assert largura["scroll"]<=largura["client"]+1,largura
        print(f"PASS {nome}: seleção, tarifas, ordenação, horários, preferências, falhas e responsividade",flush=True)
    except Exception:
        page.screenshot(path=str(PASTA/f"{nome}-falha.png"),full_page=True)
        raise
    finally:
        page.close()
if __name__=="__main__":
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        falhas=[]
        try:
            for nome,viewport in (("desktop",{"width":1440,"height":900}),("mobile",{"width":390,"height":844})):
                try:
                    executar(browser,nome,viewport)
                except Exception:
                    falhas.append(nome)
                    traceback.print_exc()
        finally:
            browser.close()
        if falhas:
            raise SystemExit("Falhas E2E: "+", ".join(falhas))
