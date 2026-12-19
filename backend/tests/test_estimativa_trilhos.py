from datetime import date, datetime, timedelta
from copy import deepcopy
import pytest
from backend.src.estimativa_tarifa import estimar_tarifas

HOJE=date(2026,12,19)
def leg(modo='SUBWAY', linha='METRÔ L1', minuto=0, inicio='2026-12-19T10:00:00-03:00'):
    t=datetime.fromisoformat(inicio)+timedelta(minutes=minuto)
    return dict(mode=modo,agencyName='SPTRANS',agencyUrl='http://www.sptrans.com.br/?v=1',routeId='br-sao-paulo_'+linha,tripId=linha+str(minuto),startTime=t.isoformat(),endTime=(t+timedelta(minutes=10)).isoformat(),**{'from':{'name':'Origem','stopId':'origem'},'to':{'name':'Paraíso','stopId':'paraiso'}})
def resultado(legs,hoje=HOJE):
    return estimar_tarifas({'legs':legs},hoje=hoje)
def precos(legs):
    return [c['centavos'] for c in resultado(legs)['cenarios']]

def test_metro_e_trem_unitarios():
    assert precos([leg()])==[540,540]
    assert precos([leg('SUBURBAN','CPTM L9')])==[540,540]

@pytest.mark.parametrize('inverter',[False,True])
def test_integracao_nas_duas_ordens(inverter):
    a,b=leg('BUS','775F-10'),leg(minuto=20)
    if inverter:a,b=leg(),leg('BUS','775F-10',20)
    original=deepcopy([a,b]);assert precos([a,b])==[938,1070]
    assert [a,b]==original

@pytest.mark.parametrize('minuto,esperado',[(120,[938,1070]),(121,[1070])])
def test_limite_duas_horas(minuto,esperado):
    assert precos([leg('BUS','A'),leg(minuto=minuto)])==esperado

@pytest.mark.parametrize('minuto,esperado',[(180,[938,1070]),(181,[1070])])
def test_limite_tres_horas(minuto,esperado):
    assert precos([leg(),leg('BUS','A',minuto)])==esperado

def test_transferencia_conhecida_nao_cobra_duas_passagens():
    a,b=leg(),leg(linha='METRÔ L2',minuto=20)
    b['from']=deepcopy(a['to'])
    w={'mode':'WALK','from':deepcopy(a['to']),'to':deepcopy(a['to'])}
    assert precos([a,w,b,leg('BUS','A',40)])==[938,1070]
    b['from']['stopId']='outra'
    assert resultado([a,w,b])['status']=='indisponivel'

def test_reentrada_e_transferencia_desconhecida_bloqueadas():
    a,b=leg(),leg(linha='METRÔ L2',minuto=40)
    b['from']=deepcopy(a['to'])
    assert precos([a,leg('BUS','A',20),b])==[]
    a['to']['name']=b['from']['name']='Desconhecida'
    assert precos([a,b])==[]

def test_domingo_nao_isenta_trilhos():
    assert precos([leg(inicio='2026-12-20T10:00:00-03:00'),leg('BUS','A',20,inicio='2026-12-20T10:00:00-03:00')])==[540,540]

def test_madrugador_mantem_qrcode_sem_inventar_hora_da_catraca():
    r=resultado([leg(inicio='2026-12-19T05:00:00-03:00')])
    assert [c['centavos'] for c in r['cenarios']]==[540]
    assert 'Madrugador' in r['aviso']

@pytest.mark.parametrize('campo,valor',[('agencyName','OUTRA'),('agencyUrl','https://sptrans.com.br.evil.test'),('startTime','sem-data'),('tripId',None),('routeId','br-sao-paulo_METRÔ L17')])
def test_dados_nao_cobertos(campo,valor):
    l=leg();l[campo]=valor;assert precos([l])==[]

def test_tabela_expirada():
    assert resultado([leg()],hoje=date(2027,1,1))['status']=='indisponivel'

def test_onibus_repetido_ou_excesso_preserva_somente_avulso():
    assert precos([leg(),leg('BUS','A',20),leg('BUS','A',40)])==[1600]
    assert precos([leg()]+[leg('BUS',str(i),20+i*20) for i in range(4)])==[2660]

def test_horario_utc_convertido():
    assert precos([leg(inicio='2026-12-19T13:00:00Z')])==[540,540]


def test_transferencia_com_estacao_nula():
    a,b=leg(),leg(linha='METRÔ L2',minuto=20)
    a['to']=None
    assert precos([a,b])==[]
