import io
import zipfile
from datetime import datetime
import pytest
from backend.src.transporte.atualizacao import validar_url, recurso_artesp, inspecionar_gtfs, tarifas_sptrans
from backend.src.transporte.importar_gtfs import importar_gtfs
from backend.tests.fixtures.gerar_gtfs_demo import gerar_gtfs_mini_zip
from backend.src.db.conexao import conectar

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
