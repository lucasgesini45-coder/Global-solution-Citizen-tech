import io
import zipfile
from datetime import datetime
import pytest
from backend.src.transporte.atualizacao import validar_url, recurso_artesp, inspecionar_gtfs, tarifas_sptrans
from backend.src.transporte.importar_gtfs import importar_gtfs
from backend.tests.fixtures.gerar_gtfs_demo import gerar_gtfs_mini_zip
from backend.src.db.conexao import conectar

pytestmark = pytest.mark.usefixtures("isolar_relatorios")

def test_url_oficial():
    assert validar_url("https://www.sptrans.com.br/tarifas")
    for url in ("http://www.sptrans.com.br","https://www.sptrans.com.br.evil.test","https://x@www.sptrans.com.br"):
        with pytest.raises(ValueError): validar_url(url)

def test_ckan_mais_recente():
    r=lambda id,d: {"id":id,"format":"ZIP","last_modified":d,"url":"https://dadosabertos.artesp.sp.gov.br/"+id+".zip"}
    assert recurso_artesp({"success":True,"result":{"resources":[r("antigo","2025-01-01"),r("novo","2025-02-01")]}})["id"]=="novo"

def test_inspecao_gtfs():
    assert inspecionar_gtfs(gerar_gtfs_mini_zip())["inventario"]["stops.txt"]==9
    with pytest.raises(zipfile.BadZipFile): inspecionar_gtfs(b"html")

def test_sptrans_tabela_completa():
    linhas=[("Dinheiro • Ônibus","5,30")]
    for p,vals in [("Comum",("5,30","5,40","9,38")),("Vale-Transporte",("5,82","5,92","11,32")),("Estudante",("2,65","2,70","5,35"))]:
        linhas.extend([(f"Crédito Eletrônico {p} • Ônibus",vals[0]),(f"Crédito Eletrônico {p} • Sistema Metroferroviário",vals[1]),(f"Integração Ônibus + Sistema Metroferroviário • {p}",vals[2])])
    html="<p>Atualizado em 06/01/2026</p><table>"+"".join(f"<tr><td>{k}</td><td>R$ {v}</td></tr>" for k,v in linhas)+"</table>"
    assert tarifas_sptrans(html)["valores"]["comum_integrada"]==938
    with pytest.raises(ValueError): tarifas_sptrans(html.replace("9,38",""))

def test_atualizacao_protegida_rejeita_feed_expirado(tmp_path):
    p=tmp_path/"feed.zip"; p.write_bytes(gerar_gtfs_mini_zip())
    db=tmp_path/"db.sqlite"
    importar_gtfs("sptrans",p,"https://www.sptrans.com.br",origem_dados="real",caminho_banco=db)
    with zipfile.ZipFile(p) as z:
        arquivos={n:z.read(n) for n in z.namelist()}
    arquivos["feed_info.txt"]=b"feed_publisher_name,feed_publisher_url,feed_lang,feed_start_date,feed_end_date\nSPTrans,https://www.sptrans.com.br,pt,20200101,20201231\n"
    with zipfile.ZipFile(p,"w") as z:
        for n,b in arquivos.items(): z.writestr(n,b)
    with pytest.raises(ValueError,match="rejeitada"):
        importar_gtfs("sptrans",p,"https://www.sptrans.com.br",origem_dados="real",caminho_banco=db,
                      hoje=datetime(2026,12,7),proteger_atualizacao=True)
    con=conectar(db)
    assert con.execute("SELECT count(*) FROM feeds WHERE ativo=1").fetchone()[0]==1
    con.close()


# Testes de integração isolados: I/O remoto substituído por fixtures,
# processamento, persistência de relatórios e decisão executados de verdade.
import json
from unittest.mock import Mock, patch
from backend.src.transporte import atualizacao as at

URL_ZIP = "https://dadosabertos.artesp.sp.gov.br/gtfs.zip"
URL_REGIONAL = "https://www.sptrans.com.br/gtfs.zip"

def html_tarifas(dinheiro="5,30"):
    linhas=[("Dinheiro • Ônibus",dinheiro)]
    for p,vals in [("Comum",("5,30","5,40","9,38")),("Vale-Transporte",("5,82","5,92","11,32")),("Estudante",("2,65","2,70","5,35"))]:
        linhas.extend([(f"Crédito Eletrônico {p} • Ônibus",vals[0]),
                       (f"Crédito Eletrônico {p} • Sistema Metroferroviário",vals[1]),
                       (f"Integração Ônibus + Sistema Metroferroviário • {p}",vals[2])])
    return "<p>Atualizado em 06/01/2026</p><table>"+"".join(f"<tr><td>{k}</td><td>R$ {v}</td></tr>" for k,v in linhas)+"</table>"

def zip_modificado(substituir=None, retirar=()):
    with zipfile.ZipFile(io.BytesIO(gerar_gtfs_mini_zip())) as z:
        arquivos={n:z.read(n) for n in z.namelist() if n not in retirar}
    arquivos.update(substituir or {})
    memoria=io.BytesIO()
    with zipfile.ZipFile(memoria,"w") as z:
        for n,b in arquivos.items():
            z.writestr(n,b)
    return memoria.getvalue()

def ckan(recursos):
    return {"success":True,"result":{"resources":recursos}}

def recurso(id="atual",data="2026-12-03",**kw):
    return {"id":id,"format":"ZIP","last_modified":data,"url":URL_ZIP,**kw}

@pytest.fixture
def fontes(monkeypatch):
    for sistema in ("SPTRANS","METROFERROVIARIO","EMTU"):
        monkeypatch.delenv("CITIZEN_GTFS_"+sistema+"_URL",raising=False)
    dados={at.SPTRANS:html_tarifas().encode(), at.CKAN:json.dumps(ckan([recurso()])).encode(),
           URL_ZIP:gerar_gtfs_mini_zip(),URL_REGIONAL:gerar_gtfs_mini_zip()}
    def baixar(url,limite):
        valor=dados[url]
        if isinstance(valor,Exception):
            raise valor
        return valor
    monkeypatch.setattr(at,"baixar",baixar)
    return dados

def ler(p):
    return json.loads(p.read_text(encoding="utf-8"))

def test_executar_coleta_sem_publicar(tmp_path,fontes):
    assert at.executar(tmp_path)
    rel=ler(tmp_path/"resumo.json")
    assert rel["fontes"]["sptrans_tarifas"]["mudancas"]=={}
    assert rel["fontes"]["artesp_gtfs_tarifas"]["publicacao"]=="revisao_regional_necessaria"
    assert rel["fontes"]["emtu_gtfs"]["status"]=="nao_configurado"
    assert ler(tmp_path/"artesp-candidato.json")["sha256"]
    assert ler(tmp_path/"sptrans-candidato.json")["valores"]["dinheiro"]==530

def test_mudanca_de_valor_apenas_candidata(tmp_path,fontes):
    fontes[at.SPTRANS]=html_tarifas("5,40").encode()
    assert at.executar(tmp_path)
    assert ler(tmp_path/"sptrans-candidato.json")["mudancas"]["dinheiro"]=={"atual":530,"oficial":540}
    assert ler(tmp_path/"resumo.json")["fontes"]["sptrans_tarifas"]["publicacao"]=="revisao_necessaria"

def test_falha_de_fonte_nao_impede_outra(tmp_path,fontes):
    fontes[at.SPTRANS]=TimeoutError("indisponivel")
    assert not at.executar(tmp_path)
    rel=ler(tmp_path/"resumo.json")["fontes"]
    assert rel["sptrans_tarifas"]["status"]=="falha"
    assert rel["artesp_gtfs_tarifas"]["status"]=="coletado"
    assert not (tmp_path/"sptrans-candidato.json").exists()

def test_regional_somente_validacao(tmp_path,fontes,monkeypatch):
    monkeypatch.setenv("CITIZEN_GTFS_SPTRANS_URL",URL_REGIONAL)
    with patch("backend.src.transporte.importar_gtfs.importar_gtfs") as importar:
        assert at.executar(tmp_path)
        importar.assert_not_called()
    assert ler(tmp_path/"resumo.json")["fontes"]["sptrans_gtfs"]["publicacao"]=="somente_validacao"

def test_regional_aplicar_com_protecao(tmp_path,fontes,monkeypatch):
    monkeypatch.setenv("CITIZEN_GTFS_SPTRANS_URL",URL_REGIONAL)
    def importar(sistema,arquivo,url,**kw):
        assert arquivo.read_bytes()==fontes[URL_REGIONAL]
        assert sistema=="sptrans" and url==URL_REGIONAL
        assert kw=={"origem_dados":"real","proteger_atualizacao":True}
        return {"status":"sucesso"}
    with patch("backend.src.transporte.importar_gtfs.importar_gtfs",side_effect=importar):
        assert at.executar(tmp_path,aplicar_gtfs=True)
    assert ler(tmp_path/"resumo.json")["fontes"]["sptrans_gtfs"]["publicacao"]=="sucesso"

def test_regional_importador_rejeita(tmp_path,fontes,monkeypatch):
    monkeypatch.setenv("CITIZEN_GTFS_SPTRANS_URL",URL_REGIONAL)
    with patch("backend.src.transporte.importar_gtfs.importar_gtfs",side_effect=ValueError("rejeitada")):
        assert not at.executar(tmp_path,aplicar_gtfs=True)
    assert ler(tmp_path/"resumo.json")["fontes"]["sptrans_gtfs"]["status"]=="falha"

def test_ckan_recusa_invalidos():
    with pytest.raises(ValueError,match="CKAN"):
        at.recurso_artesp({"success":False})
    itens=[{**recurso("pdf"),"format":"PDF"},recurso("inativo",state="deleted"),
           recurso("semdata",None),recurso("invalido","sem-data"),recurso("futuro","2999-01-01")]
    with pytest.raises(ValueError,match="Sem recurso"):
        at.recurso_artesp(ckan(itens))
    assert at.recurso_artesp(ckan(itens+[recurso()]))["id"]=="atual"

def test_gtfs_incompleto_vazio_e_excessivo(monkeypatch):
    with pytest.raises(ValueError,match="incompleto"):
        at.inspecionar_gtfs(zip_modificado(retirar=("routes.txt",)))
    with pytest.raises(ValueError,match="vazia"):
        at.inspecionar_gtfs(zip_modificado({"routes.txt":b"route_id\n"}))
    monkeypatch.setattr(at,"MAX_UNCOMPRESSED",1)
    with pytest.raises(ValueError,match="excessivo"):
        at.inspecionar_gtfs(gerar_gtfs_mini_zip())

def test_tarifas_gtfs_candidatas_sem_inferir_secao():
    dados=zip_modificado({
        "fare_attributes.txt":b"fare_id,price,currency_type\na,6.30,BRL\nb,NaN,BRL\nc,-2,BRL\nd,1.001,BRL\ne,7,USD\nf,abc,BRL\n",
        "fare_rules.txt":b"fare_id,route_id,origin_id,destination_id,contains_id\na,226,A,B,\nb,226,,,\nc,226,,,\nd,226,,,\ne,226,,,\nf,226,,,\na,,,,\n"
    })
    r=at.inspecionar_gtfs(dados)
    assert r["tarifas_candidatas"]==[{"route_id":"226","fare_id":"a","centavos":630,
                                     "origin_id":"A","destination_id":"B","contains_id":""}]

def test_download_limites_e_destino(monkeypatch):
    resposta=Mock()
    resposta.geturl.return_value=URL_ZIP
    resposta.read.return_value=b"abc"
    contexto=Mock()
    contexto.__enter__=Mock(return_value=resposta)
    contexto.__exit__=Mock(return_value=False)
    opener=Mock()
    opener.open.return_value=contexto
    monkeypatch.setattr(at,"build_opener",lambda handler: opener)
    assert at.baixar(URL_ZIP,3)==b"abc"
    with pytest.raises(ValueError,match="tamanho"):
        at.baixar(URL_ZIP,2)
    resposta.geturl.return_value="https://example.org/gtfs.zip"
    with pytest.raises(ValueError,match="oficiais"):
        at.baixar(URL_ZIP,3)

def test_redirecionamento_restrito():
    from urllib.request import Request
    h=at.RedirecionamentoOficial()
    req=Request(URL_ZIP)
    with pytest.raises(ValueError,match="oficiais"):
        h.redirect_request(req,None,302,"Found",{},"https://example.org/")
    r=h.redirect_request(req,None,302,"Found",{},URL_REGIONAL)
    assert r.full_url==URL_REGIONAL

@pytest.mark.parametrize("html",[html_tarifas().replace("Atualizado em","Sem data"),
                                html_tarifas().replace("06/01/2026","01/01/2999"),
                                html_tarifas().replace("</table>","<tr><td>Dinheiro Ônibus</td><td>R$ 9,99</td></tr></table>"),
                                html_tarifas().replace("</table>","<tr><td>Crédito Eletrônico Comum Ônibus</td><td>R$ 9,99</td></tr></table>"),
                                html_tarifas().replace("</table>","<tr><td>Integração Ônibus + Sistema Metroferroviário Comum</td><td>R$ 9,99</td></tr></table>")])
def test_sptrans_rejeita_data_e_duplicidade(html):
    with pytest.raises(ValueError):
        at.tarifas_sptrans(html)

def test_cli_status(tmp_path,fontes):
    assert at.main(["--saida",str(tmp_path)])==0
    fontes[at.CKAN]=b"{}"
    assert at.main(["--saida",str(tmp_path)])==1
