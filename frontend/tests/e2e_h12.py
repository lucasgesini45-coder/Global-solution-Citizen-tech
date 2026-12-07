"""Validação visual específica H12 no navegador, com API de rotas e tiles reais.
Somente as sugestões de endereço são controladas para reproduzir os pontos
públicos auditados na H12. Não simula resposta de rota, tarifa ou geometria.
"""
import json
import re
import traceback
from datetime import datetime, timezone
from time import perf_counter
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright, expect
from e2e_mapa_real import BASE, API, PASTA, conferir_mapa, conferir_visibilidade, assinatura

ORIGEM={"nome":"Estação Osasco, Osasco","lat":-23.52783,"lon":-46.77592,"fonte":"https://mapcarta.com/pt/N184047839"}
DESTINO={"nome":"Estação Consolação, São Paulo","lat":-23.5577778,"lon":-46.6605556,"fonte":"https://pt.wikipedia.org/wiki/Esta%C3%A7%C3%A3o_Consola%C3%A7%C3%A3o"}
FONTE="https://trilhos.motiva.com.br/linha-4-amarela/estacoes/pinheiros/"

def escolher(page,campo,ponto):
    entrada=page.get_by_label(campo,exact=True)
    entrada.fill(ponto["nome"])
    page.get_by_role("button",name="Selecionar "+ponto["nome"],exact=True).click(timeout=15000)
    expect(entrada).to_have_value(ponto["nome"])

def capturar(page,loc,nome):
    expect(loc).to_be_visible()
    loc.evaluate("(el) => el.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})")
    # Capturar a seção e também o viewport para revelar eventual sobreposição.
    loc.screenshot(path=str(PASTA/f"{nome}.png"))
    page.screenshot(path=str(PASTA/f"{nome}-viewport.png"))
    return loc.bounding_box()

def candidato(r):
    lacunas=r.get("lacunas_geometria") or []
    etapas=r.get("etapas") or []
    internas=[e for e in etapas if (e.get("transferencia_interna") or {}).get("estacao")=="Pinheiros"]
    return (r.get("geometria_completa") is False and len(internas)==1 and
            any((l.get("transferencia_interna") or {}).get("estacao")=="Pinheiros" for l in lacunas) and
            r.get("tarifa_centavos") is None and r.get("tarifa",{}).get("status")=="parcial" and
            any(ref.get("centavos")==540 for ref in r["tarifa"].get("referencias_integracao",[])) and
            r.get("caminhada_m") is None and len(r.get("trechos",[]))>0)

def executar(browser,nome,viewport):
    page=browser.new_page(viewport=viewport,locale="pt-BR",timezone_id="America/Sao_Paulo")
    erros=[];rede=[];falhas=[]
    page.on("pageerror",lambda e:erros.append(str(e)))
    page.on("response",lambda r:rede.append({"url":r.url,"status":r.status}) if r.url.startswith(API) or "openfreemap.org" in r.url or "unpkg.com/maplibre-gl" in r.url else None)
    page.on("requestfailed",lambda r:falhas.append({"url":r.url,"erro":r.failure}) if r.url.startswith(API) or "openfreemap.org" in r.url or "unpkg.com/maplibre-gl" in r.url else None)
    def sugestao(route):
        q=parse_qs(urlparse(route.request.url).query).get("q",[""])[0]
        candidatos=[p for p in (ORIGEM,DESTINO) if p["nome"]==q]
        route.fulfill(json={"resultados":candidatos,"fonte":"pontos públicos auditados H12"},headers={"Access-Control-Allow-Origin":"*"})
    page.route(API+"/enderecos/sugestoes?*",sugestao)
    e={"cenario":"H12","viewport":viewport,"consultado_em":datetime.now(timezone.utc).isoformat(),
       "modo":"rota_real_e_tiles_reais_sugestoes_controladas","origem":ORIGEM,"destino":DESTINO,"status":"falha"}
    try:
        page.goto(BASE.rstrip("/") + "/projeto",wait_until="domcontentloaded",timeout=60000)
        buscar=page.get_by_role("button",name="Encontrar trajeto")
        expect(buscar).to_be_visible(timeout=30000)
        escolher(page,"ORIGEM",ORIGEM)
        escolher(page,"DESTINO",DESTINO)
        page.get_by_role("button",name="Todos",exact=True).click()
        page.get_by_role("button",name="Bilhete Único",exact=True).click()
        inicio=perf_counter()
        with page.expect_response(lambda r:r.url==API+"/rotas/reais" and r.request.method=="POST",timeout=65000) as resp:
            buscar.click()
        r=resp.value; dados=r.json()
        e.update(http=r.status,pedido=r.request.post_data_json,resposta_app=dados,latencia_http_segundos=round(perf_counter()-inicio,3))
        assert r.ok,(r.status,dados)
        assert dados["tipo"]=="rota_real" and "Transitous" in dados["fonte"]
        assert e["pedido"]["modal"]=="todos" and e["pedido"]["pagamento"]=="bilhete_unico",e["pedido"]
        for k,p in (("origem",ORIGEM),("destino",DESTINO)):
            assert abs(e["pedido"][k]["lat"]-p["lat"])<1e-7 and abs(e["pedido"][k]["lon"]-p["lon"])<1e-7,e["pedido"]
        opcoes=dados.get("alternativas") or []
        indice=next((i for i,x in enumerate(opcoes) if candidato(x)),None)
        assert indice is not None,"Nenhuma alternativa H12 com transferência documentada, tarifa condicionada e lacuna real"
        rota=opcoes[indice]
        e["alternativa_selecionada"]=indice+1
        interna=next(t for t in rota["etapas"] if t.get("transferencia_interna"))
        assert interna["trajeto"]==[] and interna["distancia_m"] is None and interna["geometria_disponivel"] is False,interna
        assert rota["trajeto"]==[] and len(rota["trechos"])==sum(t["geometria_disponivel"] for t in rota["etapas"]),rota["lacunas_geometria"]
        assert interna["transferencia_interna"]["fonte_url"]==FONTE
        detalhe=page.get_by_test_id("detalhe-trajeto")
        expect(detalhe).to_be_visible(timeout=20000)
        if indice>0:
            expandir=page.get_by_role("button",name=re.compile(r"^Ver todas as \d+ alternativas$"))
            if indice>=3 and expandir.count():
                expandir.click()
            page.get_by_role("button",name=re.compile(rf"^Alternativa {indice+1} ·")).click()
        expect(detalhe.get_by_text(f"Alternativa selecionada {indice+1}",exact=False)).to_be_visible()
        mapa=page.get_by_test_id("mapa-real")
        e["mapa"]=conferir_mapa(page,mapa,rota)
        mapa.screenshot(path=str(PASTA/f"{nome}-01-mapa.png"))
        page.screenshot(path=str(PASTA/f"{nome}-01-mapa-viewport.png"))
        aviso=page.get_by_test_id("aviso-mapa")
        expect(aviso.get_by_text("Mapa parcial:",exact=False)).to_be_visible()
        bloco=aviso.get_by_test_id("aviso-transferencia-interna")
        expect(bloco.get_by_text("Integração interna em Pinheiros · sem traçado interno",exact=True)).to_be_visible()
        expect(bloco.get_by_text("Siga a sinalização interna",exact=False)).to_be_visible()
        expect(bloco.get_by_text(FONTE,exact=True)).to_be_visible()
        e["aviso_caixa"]=capturar(page,aviso,f"{nome}-02-aviso")
        expect(detalhe.get_by_text("Tarifa parcial / condicionada",exact=True)).to_be_visible()
        referencia=detalhe.get_by_test_id("referencia-integracao").filter(has_text="Valor de referência · R$ 5,40").first
        expect(referencia.get_by_text("Valor de referência · R$ 5,40",exact=True)).to_be_visible()
        expect(referencia.get_by_text("área paga",exact=False)).to_be_visible()
        e["referencia_caixa"]=capturar(page,referencia,f"{nome}-03-tarifa")
        etapa=detalhe.get_by_test_id("etapa-transferencia-interna")
        expect(etapa.get_by_text("Transferência interna",exact=True)).to_be_visible()
        expect(etapa.get_by_text("Trecho sem geometria disponível.",exact=True)).to_be_visible()
        expect(etapa.get_by_text("Integração gratuita documentada",exact=False)).to_be_visible()
        expect(etapa.get_by_text(FONTE,exact=True)).to_be_visible()
        e["etapa_caixa"]=capturar(page,etapa,f"{nome}-04-transferencia")
        largura=page.evaluate("({scroll:document.documentElement.scrollWidth,client:document.documentElement.clientWidth})")
        assert largura["scroll"]<=largura["client"]+1,largura
        assert not erros,erros
        e["status"]="aprovado"
        print(f"PASS {nome}: H12 alternativa {indice+1}, {len(rota['trechos'])} trechos reais, transferência sem traçado, tarifa condicionada e layout",flush=True)
    except Exception as exc:
        e["erro"]=str(exc)
        page.screenshot(path=str(PASTA/f"{nome}-falha.png"))
        raise
    finally:
        e.update(rede=rede,falhas_rede=falhas,erros_js=erros)
        (PASTA/f"{nome}.json").write_text(json.dumps(e,ensure_ascii=False,indent=2),encoding="utf-8")
        page.close()

if __name__=="__main__":
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        falhas=[]
        try:
            for nome,viewport in (("h12-desktop",{"width":1440,"height":900}),("h12-mobile",{"width":390,"height":844})):
                try:
                    executar(browser,nome,viewport)
                except Exception:
                    falhas.append(nome)
                    traceback.print_exc()
        finally:
            browser.close()
        if falhas:
            raise SystemExit("Falhas H12: "+", ".join(falhas))
