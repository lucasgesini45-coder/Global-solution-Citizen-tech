from copy import deepcopy
from backend.src import transitous_api as api


def test_preserva_ids_horarios_e_nao_altera_fonte(monkeypatch):
    monkeypatch.setattr(api, 'decodificar_polilinha', lambda _: [[-23.5,-46.6],[-23.6,-46.7]])
    leg={'mode':'BUS','agencyId':'fonte:operador','routeId':'fonte:linha',
         'tripId':'fonte:viagem','directionId':'0','duration':121,
         'startTime':'2026-12-10T08:00:00-03:00','endTime':'2026-12-10T08:02:01-03:00',
         'scheduledStartTime':'2026-12-10T08:00:00-03:00','realTime':False,
         'from':{'name':'Mesmo nome','stopId':'A','lat':-23.5,'lon':-46.6},
         'to':{'name':'Mesmo nome','stopId':'B','lat':-23.6,'lon':-46.7}}
    antes=deepcopy(leg)
    t=api._trechos_viagem({'legs':[leg]})[0]
    m=t['metadados_provedor']
    for k in ('agencyId','routeId','tripId','directionId','startTime','endTime','scheduledStartTime','realTime'):
        assert m[k]==leg[k]
    assert m['from']['stopId']=='A' and m['to']['stopId']=='B'
    assert t['paradas'][1]['metadados_provedor']['stopId']=='B'
    assert t['duracao_segundos']==121
    assert not t['geometria_sem_deslocamento']
    assert leg==antes


def test_transferencia_zero_nao_vira_espera_ou_acessivel(monkeypatch):
    monkeypatch.setattr(api, 'decodificar_polilinha',lambda _: [[-23.5,-46.6]]*2)
    t=api._trechos_viagem({'legs':[{'mode':'WALK','duration':120,'distance':0}]})[0]
    assert t['modal']=='WALK' and t['geometria_sem_deslocamento']
    assert t['aviso_geometria'] and t['duracao_segundos']==120
    assert t['metadados_provedor']['tripId'] is None
    assert t['metadados_provedor']['from']['stopId'] is None
    assert 'passagem_sem_degraus' not in t


def test_tipos_invalidos_nao_viram_identificadores():
    assert api._metadados_provedor({'tripId':False,'stopId':123,'agencyId':' '},('tripId','stopId','agencyId'))==dict.fromkeys(('tripId','stopId','agencyId'))
    for valor in (None, True, -1, float('nan'), float('inf'), '120'):
        assert api._duracao_segundos({'duration':valor}) is None


def test_metadados_chegam_a_alternativa_exportavel(monkeypatch):
    from backend.src.enderecos_api import Coordenadas
    v={'id':'ITINERARIO_OPACO','duration':3480,'startTime':'2026-12-10T08:00:00Z',
       'endTime':'2026-12-10T08:58:00Z',
       'legs':[{'mode':'BUS','duration':3240,'tripId':'VIAGEM',
                'legGeometry':{'points':'vww|k@fj__xAhk@io@','precision':6}},
               {'mode':'WALK','duration':240,'legGeometry':{}}]}
    monkeypatch.setattr(api,'_json_http',lambda *a,**kw:{'itineraries':[v]})
    r=api.consultar_transitous(Coordenadas(lat=-23.55,lon=-46.63),Coordenadas(lat=-23.56,lon=-46.64),'todos')
    alt=r['alternativas'][0]
    assert alt['metadados_provedor']['id']=='ITINERARIO_OPACO'
    assert alt['duracao_segundos']==3480
    assert alt['trechos'][0]['duracao_segundos']==3240
    assert alt['trechos'][0]['metadados_provedor']['tripId']=='VIAGEM'
    assert alt['quantidade_etapas_sem_geometria']==1
    assert alt['seguranca']['status']=='nao_verificada'
