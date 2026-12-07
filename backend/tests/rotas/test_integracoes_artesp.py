from datetime import datetime
from unittest.mock import patch
import pytest
from backend.src.rotas.tarifas_reais import calcular_tarifa_real

@pytest.fixture(autouse=True)
def relogio():
    with patch("backend.src.rotas.tarifas_reais.datetime", wraps=datetime) as m:
        m.now.return_value=datetime.fromisoformat("2026-12-07T09:00:00-03:00")
        yield

def bus(codigo="226",hora="09:00"):
    return {"modal":"BUS","operador":"ARTESP","route_short_name":codigo,
            "route_id":"br-ARTESP_"+codigo,"agency_url":"http://www.artesp.sp.gov.br",
            "embarque":f"2026-12-07T{hora}:00-03:00","para":"Terminal Varginha"}

def rail(hora="10:00",linha="CPTM L9"):
    return {"modal":"RAIL","operador":"CPTM","route_short_name":linha,
            "embarque":f"2026-12-07T{hora}:00-03:00","de":"Varginha","para":"Luz"}

@pytest.mark.parametrize("linha,comum,vt",[("226",1020,1072),("125BI1",1030,1082),("032",1105,1157),("563",930,982)])
def test_top_integrado(linha,comum,vt):
    assert calcular_tarifa_real([bus(linha),rail()],"top")["total_centavos"]==comum
    assert calcular_tarifa_real([bus(linha),rail()],"top","vale_transporte",True)["total_centavos"]==vt

def test_sentido_inverso():
    assert calcular_tarifa_real([rail("09:00"),bus(hora="10:00")],"top")["total_centavos"]==1020

def test_janela():
    assert calcular_tarifa_real([bus(),rail("12:00")],"top")["total_centavos"]==1020
    assert calcular_tarifa_real([bus(),rail("12:01")],"top")["total_centavos"] is None

def test_nao_presume_pagamento_e_elegibilidade():
    assert calcular_tarifa_real([bus(),rail()],"bilhete_unico")["total_centavos"] is None
    assert calcular_tarifa_real([bus(),rail()],"top","vale_transporte")["total_centavos"] is None
    assert calcular_tarifa_real([bus(),rail(),rail("11:00")],"top")["total_centavos"] is None

def test_especial_linha5_nao_inferida():
    e=rail(linha="METRÔ L5");e.update(modal="SUBWAY",operador="Metrô de São Paulo")
    r=calcular_tarifa_real([bus("563"),e],"top")
    assert r["status"]=="parcial" and r["total_centavos"] is None
    assert r["referencias_integracao"][0]["centavos"]==540

def test_tdi_referencia_e_nao_total():
    municipal={"modal":"BUS","operador":"SPTRANS","linha":"6003-10","embarque":"2026-12-07T10:00:00-03:00","de":"Terminal Varginha"}
    r=calcular_tarifa_real([bus(),municipal],"top")
    assert r["total_centavos"] is None and r["referencias_integracao"][0]["centavos"]==630
    municipal["linha"]="9999-10"
    assert "referencias_integracao" not in calcular_tarifa_real([bus(),municipal],"top")

def test_top_trilhos_e_area_paga():
    assert calcular_tarifa_real([rail()],"top")["total_centavos"]==540
    segundo=rail("11:00");segundo["de"]="Luz"
    r=calcular_tarifa_real([rail(),segundo],"top")
    assert r["status"]=="parcial" and r["total_centavos"] is None

def test_bilhete_unico_trilhos_primeiro():
    municipal={"modal":"BUS","operador":"SPTRANS","linha":"6003-10","embarque":"2026-12-07T11:00:00-03:00"}
    assert calcular_tarifa_real([rail(),municipal],"bilhete_unico")["total_centavos"]==938
