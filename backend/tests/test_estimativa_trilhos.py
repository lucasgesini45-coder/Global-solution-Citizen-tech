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


def luz(inicio='2026-12-21T10:00:00-03:00', inverter=False):
    # IDs observados no Transitous em 21/12/2026; horários de teste simulados.
    a = leg(linha='METRÔ L1', inicio=inicio)
    b = leg('REGIONAL_RAIL', 'CPTM L11', 13, inicio)
    a['to'] = {'name': 'Luz', 'stopId': 'br-sao-paulo_18872'}
    b['from'] = {'name': 'Luz', 'stopId': 'br-sao-paulo_18940'}
    if inverter:
        a['routeId'], b['routeId'] = b['routeId'], a['routeId']
        a['mode'], b['mode'] = b['mode'], a['mode']
        a['to'], b['from'] = b['from'], a['to']
    w = dict(mode='WALK', startTime=a['endTime'], endTime=b['startTime'],
             **{'from': deepcopy(a['to']), 'to': deepcopy(b['from'])})
    return [a, w, b]


@pytest.mark.parametrize('inverter', [False, True])
@pytest.mark.parametrize('dia,esperado', [('2026-12-20', [540, 540]), ('2026-12-21', [938, 1600])])
def test_luz_com_dois_onibus_e_dois_ids(dia, esperado, inverter):
    inicio = dia + 'T10:00:00-03:00'
    trechos = [leg('BUS', '6338-10', -20, inicio), *luz(inicio, inverter),
               leg('BUS', '3741-10', 40, inicio)]
    original = deepcopy(trechos)
    r = resultado(trechos, hoje=date(2026, 12, 21))
    assert [c['centavos'] for c in r['cenarios']] == esperado
    assert trechos == original


@pytest.mark.parametrize('alteracao', ['id', 'nome', 'linha', 'sem_caminhada', 'desvio',
                                      'horario_ausente', 'sem_fuso', 'sobreposicao', 'onibus_no_meio'])
def test_luz_nao_libera_ligacao_nao_confirmada(alteracao):
    a, w, b = luz()
    trechos = [a, w, b]
    if alteracao == 'id': b['from']['stopId'] = 'outra'
    elif alteracao == 'nome': b['from']['name'] = 'Outra estação'
    elif alteracao == 'linha': b['routeId'] = 'br-sao-paulo_CPTM L12'
    elif alteracao == 'sem_caminhada': trechos = [a, b]
    elif alteracao == 'desvio': w['to']['stopId'] = 'rua_fora_da_estacao'
    elif alteracao == 'horario_ausente': del w['startTime']
    elif alteracao == 'sem_fuso': w['startTime'] = '2026-12-21T10:10:00'
    elif alteracao == 'sobreposicao': w['endTime'] = '2026-12-21T10:14:00-03:00'
    elif alteracao == 'onibus_no_meio':
        b['startTime'] = '2026-12-21T10:22:00-03:00'
        trechos.insert(2, leg('BUS', 'A', 11, '2026-12-21T10:00:00-03:00'))
    assert resultado(trechos, hoje=date(2026, 12, 21))['status'] == 'indisponivel'


@pytest.mark.parametrize('inicio,disponivel', [('2026-12-21T04:29:00-03:00', False),
    ('2026-12-21T04:30:00-03:00', True), ('2026-12-21T23:46:00-03:00', True),
    ('2026-12-21T23:47:00-03:00', False), ('2026-12-21T23:55:00-03:00', False)])
def test_luz_limites_de_horario(inicio, disponivel):
    r = resultado(luz(inicio), hoje=date(2026, 12, 21))
    assert (r['status'] == 'estimativa') is disponivel


def klabin(inverter=False, inicio='2026-12-21T10:00:00-03:00'):
    # IDs conferidos no itinerário real Eucaliptos → Trianon-Masp.
    a = leg(linha='METRÔ L5', inicio=inicio)
    b = leg(linha='METRÔ L2', minuto=13, inicio=inicio)
    a['to'] = {'name': 'Chácara Klabin', 'stopId': 'br-sao-paulo_9206443'}
    b['from'] = {'name': 'Chácara Klabin', 'stopId': 'br-sao-paulo_9206550'}
    if inverter:
        a['routeId'], b['routeId'] = b['routeId'], a['routeId']
        a['to'], b['from'] = b['from'], a['to']
    w = dict(mode='WALK', startTime=a['endTime'], endTime=b['startTime'],
             **{'from': deepcopy(a['to']), 'to': deepcopy(b['from'])})
    return [a, w, b]


@pytest.mark.parametrize('inverter', [False, True])
def test_klabin_duas_linhas_cobram_uma_entrada(inverter):
    trechos = klabin(inverter)
    original = deepcopy(trechos)
    assert precos(trechos) == [540, 540]
    assert trechos == original


@pytest.mark.parametrize('alteracao', ['id', 'nome', 'linha', 'sem_caminhada', 'desvio'])
def test_klabin_nao_libera_transferencia_por_nome_apenas(alteracao):
    a, w, b = klabin()
    trechos = [a, w, b]
    if alteracao == 'id': b['from']['stopId'] = 'outro'
    elif alteracao == 'nome': b['from']['name'] = 'Santa Cruz'
    elif alteracao == 'linha': b['routeId'] = 'br-sao-paulo_METRÔ L1'
    elif alteracao == 'sem_caminhada': trechos = [a, b]
    elif alteracao == 'desvio': w['to']['stopId'] = 'rua'
    assert precos(trechos) == []


@pytest.mark.parametrize('inicio', ['2026-12-21T04:29:00-03:00', '2026-12-21T23:47:00-03:00'])
def test_klabin_transferencia_fora_do_horario_nao_estimado(inicio):
    assert precos(klabin(inicio=inicio)) == []
