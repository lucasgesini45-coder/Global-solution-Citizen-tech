from datetime import datetime
from unittest.mock import patch
from backend.src.transitous_api import detalhes_temporais
from backend.src.rotas.tarifas_reais import calcular_tarifa_real
from backend.src.transporte.importar_gtfs import importar_gtfs
from backend.tests.fixtures.gerar_gtfs_demo import gerar_gtfs_mini_zip
from backend.tests.transporte.test_importar_gtfs import criar_zip_modificado
from backend.src.db.conexao import conectar
import pytest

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
