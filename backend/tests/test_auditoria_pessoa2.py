from datetime import datetime
from unittest.mock import patch
from backend.src.transitous_api import detalhes_temporais
from backend.src.rotas.tarifas_reais import calcular_tarifa_real
from backend.src.transporte.importar_gtfs import importar_gtfs
from backend.tests.fixtures.gerar_gtfs_demo import gerar_gtfs_mini_zip
from backend.tests.transporte.test_importar_gtfs import criar_zip_modificado
from backend.src.db.conexao import conectar
import pytest

pytestmark = pytest.mark.usefixtures("isolar_relatorios")

def test_intervalos_reais():
    etapas=[
        {"modal":"BUS","linha":"A","para":"P1","embarque":"2026-12-07T09:00:00-03:00","desembarque":"2026-12-07T09:10:00-03:00","duracao_segundos":600},
        {"modal":"WALK","embarque":"2026-12-07T09:12:00-03:00","desembarque":"2026-12-07T09:15:00-03:00","duracao_segundos":180},
        {"modal":"RAIL","linha":"B","de":"P2","embarque":"2026-12-07T09:20:00-03:00","desembarque":"2026-12-07T09:40:00-03:00","duracao_segundos":1200},
    ]
    r=detalhes_temporais(etapas)
    assert r["espera_segundos"]==420 and r["caminhada_segundos"]==180
    assert r["transferencias"][0]["intervalo_segundos"]==600
    assert r["transferencias"][0]["embarque"]=="P2"
    etapas[1]["embarque"]=None
    assert detalhes_temporais(etapas)["espera_segundos"] is None

def test_domingo_onibus_e_trilhos():
    etapas=[{"modal":"BUS","operador":"SPTRANS","linha":"A","embarque":"2026-12-06T09:00:00-03:00"},
            {"modal":"RAIL","operador":"CPTM","embarque":"2026-12-06T10:00:00-03:00"}]
    with patch("backend.src.rotas.tarifas_reais.datetime",wraps=datetime) as m:
        m.now.return_value=datetime.fromisoformat("2026-12-07T09:00:00-03:00")
        assert calcular_tarifa_real(etapas,"bilhete_unico")["total_centavos"]==540
        assert calcular_tarifa_real(etapas,"bilhete_unico","estudante")["total_centavos"] is None

def test_frequencias_preservam_viagens_regulares_e_intervalos(tmp_path):
    dados=criar_zip_modificado(gerar_gtfs_mini_zip(),{"frequencies.txt":
         "trip_id,start_time,end_time,headway_secs,exact_times\nM1-000,08:00:00,09:00:00,600,1\nM1-000,10:00:00,11:00:00,600,1\n"})
    arquivo=tmp_path/"gtfs.zip"; arquivo.write_bytes(dados)
    banco=tmp_path/"gtfs.db"
    r=importar_gtfs("sptrans",arquivo,"https://www.sptrans.com.br",origem_dados="teste",caminho_banco=banco)
    assert r["n_viagens"]==357
    con=conectar(banco)
    assert con.execute("SELECT count(*) FROM viagens WHERE id LIKE 'sptrans:M1-000_freq_%'").fetchone()[0]==12
    con.close()


def _viagem_pinheiros():
    p={"name":"Pinheiros","stopId":"br-sao-paulo_18966"}
    q={"name":"Pinheiros Metrô","stopId":"br-sao-paulo_6311287"}
    geom={"points":"vww|k@fj__xAhk@io@","precision":6}
    return {"duration":1680,"legs":[
        {"mode":"REGIONAL_RAIL","routeId":"br-sao-paulo_CPTM L09","routeShortName":"CPTM L09","from":{"name":"Osasco"},"to":p,"startTime":"2026-12-07T16:21:00Z","endTime":"2026-12-07T16:36:00Z","duration":900,"legGeometry":geom},
        {"mode":"WALK","from":p,"to":q,"startTime":"2026-12-07T16:36:00Z","endTime":"2026-12-07T16:40:00Z","duration":240,"legGeometry":{"points":"","precision":6}},
        {"mode":"SUBWAY","routeId":"br-sao-paulo_METRÔ L4","routeShortName":"METRÔ L4","from":q,"to":{"name":"Paulista"},"startTime":"2026-12-07T16:40:00Z","endTime":"2026-12-07T16:49:00Z","duration":540,"legGeometry":geom}
    ]}

def test_pinheiros_conexao_documentada_sem_inventar_geometria():
    from backend.src.transitous_api import consultar_transitous
    from backend.src.enderecos_api import Coordenadas
    p=Coordenadas(lat=-23.55,lon=-46.63)
    with patch("backend.src.transitous_api._json_http",return_value={"itineraries":[_viagem_pinheiros()]}):
        r=consultar_transitous(p,p,"ferroviario")
    assert r["geometria_completa"] is False and r["trajeto"]==[]
    assert len(r["trechos"])==2 and r["caminhada_m"] is None
    assert r["etapas"][1]["trajeto"]==[] and r["etapas"][1]["distancia_m"] is None
    assert r["lacunas_geometria"][0]["etapa"]==2
    assert r["etapas"][1]["transferencia_interna"]["status"]=="conexao_documentada"
    assert r["lacunas_geometria"][0]["transferencia_interna"]["estacao"]=="Pinheiros"

@pytest.mark.parametrize("mudanca",["id","linha","data","sem_adjacencia"])
def test_pinheiros_nao_confirma_por_nome_apenas(mudanca):
    from backend.src.transitous_api import _etapas
    v=_viagem_pinheiros()
    if mudanca=="id": v["legs"][1]["from"]={"name":"Pinheiros","stopId":"outro"}
    if mudanca=="linha": v["legs"][0]["routeId"]="outro"
    if mudanca=="data":
        for l in v["legs"]:
            for k in ("startTime","endTime"): l[k]=l[k].replace("2026-12-07","2027-01-01")
    if mudanca=="sem_adjacencia": v["legs"][0]["to"]={"name":"Pinheiros","stopId":"outro"}
    etapas,_=_etapas(v)
    assert "transferencia_interna" not in etapas[1]
