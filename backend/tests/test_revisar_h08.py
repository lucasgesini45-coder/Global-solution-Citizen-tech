"""Regressões da auditoria de baldeação, sem consultas externas."""
from datetime import date
from unittest.mock import patch
import pytest
from backend.tests.homologacao.revisar_h08 import avaliar, segundos, local, sem_prefixo

DIA=date(2026,12,7)
def caso(embarque='13:41:11',desembarque='14:52:26',inicio='13:30:00',fim_freq='15:00:00'):
    a={'tripFrom':{'departure':'2026-12-07T16:30:00Z'},'startTime':'2026-12-07T16:41:00Z','endTime':'2026-12-07T17:52:00Z'}
    b={'startTime':'2026-12-07T17:55:00Z'}
    ca={'trip_id':'art','inicio':segundos(inicio),'embarque':segundos(embarque),'desembarque':segundos(desembarque)}
    cb={'trip_id':'mun','inicio':0,'embarque':441,'frequencias':[{'start_time':'14:00:00','end_time':fim_freq,'headway_secs':'360'}]}
    with patch('backend.tests.homologacao.revisar_h08.candidatos',side_effect=[[ca],[cb]]):
        return avaliar(a,b,None,None,120,DIA)

def test_conexao_compativel_mas_nao_exata():
    r=caso()
    assert r['status']=='compativel_condicionada'
    assert r['delta_artesp_seg']==[11,26]
    assert r['margem_seg']==34
    assert r['janela_municipal']['intervalo_seg']==360
    assert r['horario_municipal_exato_confirmado'] is False

def test_caminhada_inviabiliza_baldeacao():
    r=caso(desembarque='14:54:00')
    assert r['status']=='conexao_incompativel'
    assert r['margem_seg']==-60

def test_partida_diferente_nao_e_mesma_viagem():
    assert caso(inicio='13:25:00')['status']=='partida_artesp_divergente'

def test_frequencia_fora_da_janela():
    assert caso(fim_freq='14:40:00')['status']=='janela_nao_confirmada'

def test_horarios_gtfs_e_prefixos():
    assert segundos('25:10:00')==90600
    assert local('2026-12-08T04:10:00Z',DIA)==90600
    assert sem_prefixo('br-ARTESP_11611','artesp')=='11611'
    for valor in ('12:60:00','-1:00:00'):
        with pytest.raises(ValueError): segundos(valor)
    with pytest.raises(ValueError): sem_prefixo('br-sao-paulo_11611','artesp')
