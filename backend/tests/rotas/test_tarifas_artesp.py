from datetime import date, datetime
from unittest.mock import patch
from backend.src.rotas.tarifas_artesp import catalogo, referencia_artesp
from backend.src.rotas.tarifas_reais import calcular_tarifa_real
import pytest

HOJE = date(2026,12,7)
def etapa(linha="563", dia="07"):
    return {"modal":"BUS","operador":"ARTESP","route_short_name":linha,"route_id":"br-ARTESP_"+linha,
            "agency_url":"http://www.artesp.sp.gov.br","embarque":f"2026-12-{dia}T09:00:00-03:00"}

@pytest.fixture(autouse=True)
def relogio():
    with patch("backend.src.rotas.tarifas_reais.datetime", wraps=datetime) as mock:
        mock.now.return_value=datetime.fromisoformat("2026-12-07T09:00:00-03:00")
        yield

def test_catalogo_22_codigos():
    assert len(catalogo()["linhas"])==22
    assert "125BI1" in catalogo()["linhas"]

@pytest.mark.parametrize("linha,centavos",[("563",540),("226",630),("032",715),("322",770),("513",540)])
def test_tarifa_top_unitaria(linha,centavos):
    r=calcular_tarifa_real([etapa(linha)],"top")
    assert r["status"]=="confirmada"
    assert r["total_centavos"]==centavos
    assert "emtu.sp.gov.br" in r["fonte"]

def test_variante_nao_inferida():
    assert referencia_artesp(etapa("125BI2"),HOJE) is None
    assert referencia_artesp(etapa("125BI1"),HOJE)["centavos"]==640

def test_secao_nao_confirmada():
    r=calcular_tarifa_real([etapa("386")],"top")
    assert r["status"]=="parcial" and r["total_centavos"] is None
    assert r["referencias_artesp"][0]["secoes_centavos"]==[665,695]

def test_integracao_nao_inventada():
    r=calcular_tarifa_real([etapa(),etapa("226")],"top")
    assert r["total_centavos"] is None
    assert len(r["referencias_artesp"])==2

@pytest.mark.parametrize("pagamento,perfil",[(None,"comum"),("bilhete_unico","comum"),("top","estudante"),("top","vale_transporte")])
def test_pagamento_perfil_nao_inferido(pagamento,perfil):
    assert calcular_tarifa_real([etapa()],pagamento,perfil,True)["total_centavos"] is None

def test_fonte_divergente_e_catalogo_expirado():
    e=etapa()
    assert referencia_artesp(e,date(2027,1,1)) is None
    e["route_id"]="outro_563"
    assert referencia_artesp(e,HOJE) is None

def test_seletivo_apenas_referencia():
    assert calcular_tarifa_real([etapa("378")],"top")["total_centavos"] is None
