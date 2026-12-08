"""E2E web com roteamento e mapas reais, sem interceptação ou mocks.
Geocodificação pelo formulário: Photon ou catálogo de pontos públicos previamente consultados.
O resultado explicita a fonte; catálogo não comprova disponibilidade ao vivo do Photon.
Não é homologação de horários independentes nem garantia de disponibilidade.
"""
import json
import os
import re
import traceback
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from playwright.sync_api import sync_playwright, expect
from navegacao import abrir_planejador

BASE = os.environ.get("CITIZEN_WEB_URL", "http://127.0.0.1:4173")
API = "http://127.0.0.1:8000"
PASTA = Path("evidencias-frontend-real")
PASTA.mkdir(exist_ok=True)

def normalizar(s):
    return " ".join(unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode().casefold().split())

def escolher(page, campo, consulta, nomes):
    entrada=page.get_by_label(campo,exact=True)
    from urllib.parse import parse_qs, urlparse
    for tentativa in range(2):
        with page.expect_response(lambda r: "/enderecos/sugestoes?" in r.url and
                                  r.request.method=="GET" and
                                  parse_qs(urlparse(r.url).query).get("q")==[consulta],
                                  timeout=45000) as resp:
            entrada.fill(consulta)
        r=resp.value
        dados=r.json()
        if r.ok:
            break
        # Repetir apenas falha transitória de conexão, sem simular resultados
        # nem ignorar falhas definitivas. O backend já faz retry limitado.
        if tentativa or r.status!=503 or "conectar ao Photon" not in str(dados.get("detail","")):
            break
        print("Photon indisponível: uma nova tentativa após 5 segundos.",flush=True)
        entrada.fill("")
        page.wait_for_timeout(5000)
    assert r.ok,(r.status,dados)
    modo = dados.get("modo", "photon")
    assert modo in {"photon", "photon_alternativo", "catalogo_local"}, dados
    print(f"Geocodificação: {modo} ({dados.get('fonte')})",flush=True)
    candidatos=dados.get("resultados",[])
    prefixos=tuple(normalizar(n) for n in nomes)
    ponto=next((p for p in candidatos if any(normalizar(p["nome"]).split(",")[0]==n or
                  normalizar(p["nome"]).split(",")[0].startswith(n+" - ") for n in prefixos)),None)
    assert ponto is not None, f"Geocodificação não retornou o ponto solicitado: {consulta}: {candidatos}"
    if modo == "catalogo_local":
        assert ponto.get("data_consulta") and ponto.get("fonte"), ponto
    page.get_by_role("button",name="Selecionar "+ponto["nome"],exact=True).click(timeout=15000)
    expect(entrada).to_have_value(ponto["nome"])
    return {"consulta":consulta,"selecionado":ponto,"resposta":dados}

def assinatura(page, rota):
    return page.evaluate("""rota => {
      const trechos=rota.trechos?.length?rota.trechos:(rota.trajeto?.length?[{trajeto:rota.trajeto}]:[]);
      const features=trechos.filter(t=>Array.isArray(t.trajeto)&&t.trajeto.length>=2&&
        t.trajeto.every(p=>Array.isArray(p)&&p.length>=2&&p.slice(0,2).every(Number.isFinite)&&Math.abs(p[0])<=90&&Math.abs(p[1])<=180))
        .map(t=>t.trajeto.map(p=>[p[1],p[0]]));
      let hash=2166136261;
      const texto=JSON.stringify(features);
      for(let i=0;i<texto.length;i++)hash=Math.imul(hash^texto.charCodeAt(i),16777619);
      return {fingerprint:(hash>>>0).toString(16),features:features.length};
    }""",rota)

def conferir_visibilidade(page,mapa):
    # Playwright considera visível um elemento com caixa mesmo que outro painel
    # o cubra. Verificar tamanho, posição, hit-testing e ausência de sobreposição.
    mapa.evaluate("(el) => el.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})")
    page.wait_for_function("""() => {
      const el=document.querySelector('[data-testid="mapa-real"]');
      if(!el)return false;
      const r=el.getBoundingClientRect();
      return r.width>=250&&r.height>=300&&r.top>=0&&r.bottom<=innerHeight&&
        [[.25,.35],[.5,.5],[.75,.65]].every(([x,y])=>{
          const alvo=document.elementFromPoint(r.left+x*r.width,r.top+y*r.height);
          return alvo&&el.contains(alvo);
        });
    }""",timeout=15000)
    medidas=page.evaluate("""() => {
      const rect=id=>document.querySelector('[data-testid="'+id+'"]').getBoundingClientRect();
      const m=rect("mapa-real"),p=rect("painel-mapa"),r=rect("painel-resultados");
      return {mapa:{x:m.x,y:m.y,w:m.width,h:m.height},
        painel:{top:p.top,bottom:p.bottom},resultados:{top:r.top,bottom:r.bottom},
        mobile:innerWidth<1180,sem_sobreposicao:p.bottom<=r.top+1||p.right<=r.left+1||r.right<=p.left+1};
    }""")
    assert medidas["sem_sobreposicao"],medidas
    if medidas["mobile"]:
        assert medidas["painel"]["bottom"]<=medidas["resultados"]["top"]+1,medidas
    return medidas

def conferir_mapa(page, mapa, rota):
    esperado=assinatura(page,rota)
    assert esperado["features"]>0,"Provedor não retornou geometria desenhável"
    mapa.scroll_into_view_if_needed()
    expect(mapa).to_have_attribute("data-map-ready","true",timeout=60000)
    expect(mapa).to_have_attribute("data-route-fingerprint",esperado["fingerprint"],timeout=60000)
    expect(mapa).to_have_attribute("data-route-features",str(esperado["features"]),timeout=60000)
    expect(mapa).to_have_attribute("data-route-rendered",re.compile(r"^[1-9]\d*$"),timeout=60000)
    expect(mapa.locator(".maplibregl-marker")).to_have_count(2,timeout=15000)
    medidas=conferir_visibilidade(page,mapa)
    return {**esperado,"renderizadas":int(mapa.get_attribute("data-route-rendered")),
            "base_renderizada":True,"marcadores":2,"visibilidade":medidas}

def executar(browser,nome,viewport,origem,destino,modal):
    page=browser.new_page(viewport=viewport,locale="pt-BR",timezone_id="America/Sao_Paulo")
    erros=[]; rede=[]; falhas=[]
    page.on("pageerror",lambda e:erros.append(str(e)))
    def registrar(r):
        if r.url.startswith(API) or any(x in r.url for x in ("unpkg.com/maplibre-gl","openfreemap.org")):
            rede.append({"url":r.url,"status":r.status,"tipo":r.request.resource_type})
    page.on("response",registrar)
    page.on("requestfailed",lambda r:falhas.append({"url":r.url,"erro":r.failure}) if r.url.startswith(API) or "openfreemap.org" in r.url or "unpkg.com/maplibre-gl" in r.url else None)
    e={"viewport":viewport,"consultado_em":datetime.now(timezone.utc).isoformat(),"modo":"roteamento_real_sem_interceptacao","status":"falha"}
    try:
        buscar=abrir_planejador(page, BASE)
        mapa=page.get_by_test_id("mapa-real")
        mapa.scroll_into_view_if_needed()
        expect(mapa.locator("canvas.maplibregl-canvas")).to_be_visible(timeout=60000)
        expect(mapa).to_have_attribute("data-map-ready","true",timeout=60000)
        e["visibilidade_inicial"]=conferir_visibilidade(page,mapa)
        mapa.screenshot(path=str(PASTA/f"{nome}-01-mapa.png"))
        print(f"PASS {nome}: MapLibre e base OpenFreeMap renderizados",flush=True)
        e["origem"]=escolher(page,"ORIGEM",*origem)
        e["destino"]=escolher(page,"DESTINO",*destino)
        page.get_by_role("button",name=modal,exact=True).click()
        page.get_by_role("button",name="Bilhete Único",exact=True).click()
        inicio=perf_counter()
        with page.expect_response(lambda r:r.url==API+"/rotas/reais" and r.request.method=="POST",timeout=65000) as resp:
            buscar.click()
        r=resp.value
        dados=r.json()
        e["latencia_http_segundos"]=round(perf_counter()-inicio,3)
        e["http"]=r.status
        e["pedido"]=r.request.post_data_json
        e["resposta_app"]=dados
        assert r.ok,(r.status,dados)
        assert dados["tipo"]=="rota_real" and "Transitous" in dados["fonte"]
        assert dados.get("alternativas") and dados.get("etapas")
        detalhe=page.get_by_test_id("detalhe-trajeto")
        expect(detalhe).to_be_visible(timeout=15000)
        expect(detalhe.get_by_text("Fonte: Transitous",exact=False)).to_be_visible()
        e["mapa_inicial"]=conferir_mapa(page,mapa,dados)
        e["alternativas"]=len(dados["alternativas"])
        mapa.screenshot(path=str(PASTA/f"{nome}-02-mapa-rota.png"))
        page.screenshot(path=str(PASTA/f"{nome}-02-rota.png"),full_page=True)
        print(f"PASS {nome}: consulta real HTTP {r.status}, {e['alternativas']} alternativas, {e['mapa_inicial']['features']} trechos, {e['latencia_http_segundos']} s",flush=True)
        indice=next((i for i,rota in enumerate(dados["alternativas"]) if i>0 and
                     assinatura(page,rota)["features"]>0 and
                     assinatura(page,rota)["fingerprint"]!=e["mapa_inicial"]["fingerprint"]),None)
        assert indice is not None,"Não há alternativa com geometria distinta para provar atualização"
        expandir=page.get_by_role("button",name=re.compile(r"^Ver todas as \d+ alternativas$"))
        if expandir.count():
            expandir.click()
        page.get_by_role("button",name=re.compile(rf"^Alternativa {indice+1} ·")).click()
        expect(detalhe.get_by_text(f"Alternativa selecionada {indice+1}",exact=False)).to_be_visible()
        e["mapa_alternativa"]=conferir_mapa(page,mapa,dados["alternativas"][indice])
        e["alternativa_selecionada"]=indice+1
        assert e["mapa_alternativa"]["fingerprint"]!=e["mapa_inicial"]["fingerprint"]
        mapa.screenshot(path=str(PASTA/f"{nome}-03-mapa-alternativa.png"))
        page.screenshot(path=str(PASTA/f"{nome}-03-alternativa.png"),full_page=True)
        print(f"PASS {nome}: mapa atualizado com alternativa {indice+1}, sem reutilizar geometria antiga",flush=True)
        # Invalidação deve retirar o traçado anterior mantendo os marcadores.
        page.get_by_role("checkbox",name="Priorizar menos caminhada").click()
        expect(detalhe).to_have_count(0)
        mapa.scroll_into_view_if_needed()
        expect(mapa).to_have_attribute("data-route-features","0",timeout=60000)
        expect(mapa).to_have_attribute("data-route-rendered","0",timeout=60000)
        assert not erros,erros
        e["status"]="aprovado"
        print(f"PASS {nome}: traçado anterior removido; serviços reais, sem exceções JS",flush=True)
    except Exception as exc:
        e["erro"]=str(exc)
        page.screenshot(path=str(PASTA/f"{nome}-falha.png"),full_page=True)
        raise
    finally:
        e["rede"]=rede
        e["falhas_rede"]=falhas
        e["erros_js"]=erros
        (PASTA/f"{nome}.json").write_text(json.dumps(e,ensure_ascii=False,indent=2),encoding="utf-8")
        page.close()

if __name__=="__main__":
    casos=[
        ("desktop",{"width":1440,"height":900},
         ("Terminal Santo Amaro, São Paulo",["Terminal Santo Amaro"]),
         ("Terminal João Dias, São Paulo",["Terminal João Dias"]),"Ônibus"),
        ("mobile",{"width":390,"height":844},
         ("Estação Luz, São Paulo",["Estação Luz","Estação da Luz","Luz"]),
         ("Estação Brás, São Paulo",["Estação Brás","Brás"]),"Metrô / trem"),
    ]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        falhas=[]
        try:
            for caso in casos:
                try:
                    executar(browser,*caso)
                except Exception:
                    falhas.append(caso[0])
                    traceback.print_exc()
        finally:
            browser.close()
        if falhas:
            raise SystemExit("Falhas E2E reais: "+", ".join(falhas))
