from backend.src.rotas.tarifas_reais import calcular_tarifa_real
from datetime import datetime
from unittest.mock import patch
import pytest

@pytest.fixture(autouse=True)
def relogio():
    with patch('backend.src.rotas.tarifas_reais.datetime', wraps=datetime) as mock:
        mock.now.return_value = datetime.fromisoformat('2026-12-07T08:00:00-03:00')
        yield

def bus(linha="A", hora="08:00", operador="SPTrans", dia="07"):
    return {"modal":"BUS", "operador":operador, "linha":linha,
            "embarque":f"2026-12-{dia}T{hora}:00-03:00"}

def test_tarifa_comum_dinheiro():
    assert calcular_tarifa_real([bus()], "dinheiro")["total_centavos"] == 530

def test_integracao_onibus():
    assert calcular_tarifa_real([bus(), bus("B","09:00")], "bilhete_unico")["total_centavos"] == 530

def test_integracao_trilhos():
    trem = {"modal":"RAIL", "operador":"CPTM", "embarque":"2026-12-07T09:00:00-03:00"}
    assert calcular_tarifa_real([bus(), trem], "bilhete_unico")["total_centavos"] == 938

def test_operador_desconhecido():
    assert calcular_tarifa_real([bus(operador="Outro")], "dinheiro")["total_centavos"] is None

def test_estudante_sem_elegibilidade():
    assert calcular_tarifa_real([bus()], "bilhete_unico", "estudante")["total_centavos"] is None

def test_estudante_elegivel():
    assert calcular_tarifa_real([bus()], "bilhete_unico", "estudante", True)["total_centavos"] == 265

def test_domingo():
    assert calcular_tarifa_real([bus(dia="06")])["total_centavos"] == 0

def test_sem_pagamento():
    assert calcular_tarifa_real([bus()])["total_centavos"] is None

def test_mesma_linha():
    assert calcular_tarifa_real([bus(),bus(hora="09:00")],"bilhete_unico")["total_centavos"] is None

def test_caminhada():
    assert calcular_tarifa_real([{"modal":"WALK"}])["total_centavos"] == 0


def test_integracao_estudantil_dentro_de_duas_horas():
    trem = {"modal":"RAIL","operador":"CPTM","embarque":"2026-12-07T09:00:00-03:00"}
    assert calcular_tarifa_real([bus(), trem], "bilhete_unico", "estudante", True)["total_centavos"] == 535


def test_feed_sptrans_ferrovia_com_identificacao_explicita():
    etapa={"modal":"SUBWAY","operador":"SPTRANS","route_short_name":"METRÔ L2",
           "route_id":"br-sao-paulo_METRÔ L2","agency_url":"http://www.sptrans.com.br/?versao=051226",
           "embarque":"2026-12-07T09:00:00-03:00"}
    assert calcular_tarifa_real([etapa],"bilhete_unico")["total_centavos"]==540
    etapa["route_id"]="outro_METRÔ L2"
    assert calcular_tarifa_real([etapa],"bilhete_unico")["total_centavos"] is None
