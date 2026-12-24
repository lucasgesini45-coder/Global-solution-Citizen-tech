from copy import deepcopy
from datetime import date
import json
from pathlib import Path
import sys
import pytest
from backend.src.coleta_do_trajeto import criar_coleta_do_trajeto
from backend.src.coleta_acessibilidade import avaliar_coleta
from preparar_coleta_acessibilidade import main


def exportacao():
    caminhada = dict(modal='WALK', de='Porta fictícia A', para='Parada fictícia A',
                     trajeto=[[-23.55, -46.65], [-23.551, -46.651]])
    onibus = dict(modal='BUS', de='Parada fictícia A', para='Parada fictícia B',
                  trajeto=[[-23.551, -46.651], [-23.56, -46.66]],
                  metadados_provedor=dict(agencyName='Operador simulado', routeId='L1', tripId='V1',
                      startTime='2026-12-21T10:00:00-03:00',
                      **{'from': {'stopId': 'P1'}, 'to': {'stopId': 'P2'}}))
    return dict(versao_esquema='1.0', tipo_documento='TRAJETO_PARA_AVALIACAO',
                uso_operacional_autorizado=False, ordem_coordenadas=['latitude', 'longitude'],
                alternativa_selecionada=2, exportado_em='2026-12-21T13:00:00Z',
                rota=dict(fonte='PROVEDOR SIMULADO', quantidade_etapas_provedor=2,
                          quantidade_etapas_sem_geometria=0, trechos=[caminhada, onibus]))


def test_separa_caminhada_embarque_viagem_desembarque_sem_aprovar():
    doc = exportacao(); original = deepcopy(doc)
    coleta = criar_coleta_do_trajeto(doc)
    assert doc == original
    assert [r['categoria_planejamento'] for r in coleta['registros']] == ['CAMINHADA', 'EMBARQUE', 'VIAGEM', 'DESEMBARQUE']
    assert [r['referencia_etapa_local'] for r in coleta['registros']] == ['T1', 'T2', 'T2', 'T2']
    for r in coleta['registros']:
        assert r['condicao'] == 'DESCONHECIDA'
        for campo in ('id_trecho', 'id_evidencia', 'escopo_observado', 'data_observacao', 'valido_ate', 'tipo_fonte', 'referencia_fonte', 'responsavel_revisao'):
            assert r[campo] == ''
    analise = avaliar_coleta(coleta, date(2026,12,21))
    assert analise['por_situacao'] == {'PREENCHIMENTO_PENDENTE':4}
    assert not analise['uso_operacional_autorizado']
    assert coleta['contexto_trajeto']['etapas'][1]['dados_exportados'] == doc['rota']['trechos'][1]
    coleta['contexto_trajeto']['etapas'][1]['dados_exportados']['trajeto'][0][0] = 0
    assert doc == original


def test_geometria_ausente_identificadores_ausentes_e_modal_desconhecido():
    d = exportacao(); d['rota']['trechos'][0]['trajeto'] = []
    del d['rota']['trechos'][1]['metadados_provedor']
    r = criar_coleta_do_trajeto(d)
    assert any('sem geometria' in p for p in r['pendencias_planejamento'])
    assert any('tripId' in p for p in r['pendencias_planejamento'])
    d['rota']['trechos'][1]['modal'] = 'OUTRO'
    r = criar_coleta_do_trajeto(d)
    assert r['registros'][-1]['categoria_planejamento'] == 'REVISAO_ETAPA'


def test_rota_parcial_e_contagens_ausentes_permanecem_pendentes():
    d = exportacao(); d['rota']['quantidade_etapas_provedor'] = 3
    d['rota']['quantidade_etapas_sem_geometria'] = 1
    assert any('parcial' in p for p in criar_coleta_do_trajeto(d)['pendencias_planejamento'])
    del d['rota']['quantidade_etapas_provedor']
    del d['rota']['quantidade_etapas_sem_geometria']
    assert any('completude' in p for p in criar_coleta_do_trajeto(d)['pendencias_planejamento'])


@pytest.mark.parametrize('campo,valor', [('versao_esquema','2.0'), ('uso_operacional_autorizado',True),
    ('ordem_coordenadas',['longitude','latitude']), ('alternativa_selecionada',True), ('alternativa_selecionada',0), ('rota',[])])
def test_documento_invalido(campo,valor):
    d=exportacao();d[campo]=valor
    with pytest.raises(ValueError): criar_coleta_do_trajeto(d)


@pytest.mark.parametrize('campo,valor', [('trajeto',[[True,-46]]), ('trajeto',[[91,-46]]),
    ('trajeto',[[float('nan'),-46]]), ('trajeto',[[1]]), ('modal',''), ('de',None), ('metadados_provedor',[])])
def test_etapa_invalida(campo,valor):
    d=exportacao();d['rota']['trechos'][0][campo]=valor
    with pytest.raises(ValueError): criar_coleta_do_trajeto(d)


@pytest.mark.parametrize('valor', [[], {}, [None], [exportacao()['rota']['trechos'][0]]*201])
def test_lista_de_etapas_invalida(valor):
    d=exportacao();d['rota']['trechos']=valor
    with pytest.raises(ValueError): criar_coleta_do_trajeto(d)


def test_contagens_inconsistentes():
    d=exportacao();d['rota']['quantidade_etapas_sem_geometria']=1
    with pytest.raises(ValueError): criar_coleta_do_trajeto(d)


def test_cli_preserva_exportacao_e_nao_sobrescreve(tmp_path,monkeypatch,capsys):
    p=tmp_path/'trajeto escolhido.json';p.write_text(json.dumps(exportacao()))
    original=p.read_bytes()
    monkeypatch.setattr(Path,'home',lambda:tmp_path)
    monkeypatch.setattr(sys,'argv',['preparar_coleta_acessibilidade.py','--trajeto',str(p)])
    main();main()
    criados=list((tmp_path/'Downloads/rotaviva_coleta').glob('*.json'))
    assert len(criados)==2 and p.read_bytes()==original
    d=json.loads(criados[0].read_text())
    assert avaliar_coleta(d,date(2026,12,21))['por_situacao']=={'PREENCHIMENTO_PENDENTE':4}
    assert 'PENDENTE:' in capsys.readouterr().out


def test_cli_nao_mistura_importacao_e_validacao(monkeypatch):
    monkeypatch.setattr(sys,'argv',['preparar_coleta_acessibilidade.py','--trajeto','a.json','--validar','b.json'])
    with pytest.raises(SystemExit) as e: main()
    assert e.value.code==2


def test_preserva_selecao_sem_alterar_start_end_do_provedor():
    d = exportacao()
    d['rota']['trechos'][0]['de'] = 'START'
    d['rota']['trechos'][-1]['para'] = 'END'
    d['contexto_selecao'] = {
        'origem': {'nome': 'Entrada fictícia A', 'lat': -23.55, 'lon': -46.65,
                   'acesso_documentado': {'nome': 'Bloco fictício', 'aviso': 'Não confirmado'}},
        'destino': {'nome': 'Entrada fictícia B', 'lat': -23.56, 'lon': -46.66}}
    antes = deepcopy(d)
    coleta = criar_coleta_do_trajeto(d)
    assert d == antes
    assert 'Entrada fictícia A' in coleta['registros'][0]['descricao_local']
    assert 'Entrada fictícia B' in coleta['registros'][-1]['descricao_local']
    assert coleta['contexto_trajeto']['etapas'][0]['dados_exportados']['de'] == 'START'
    coleta['contexto_trajeto']['selecao_usuario']['origem']['nome'] = 'ALTERADO'
    assert d == antes
    assert all(r['condicao'] == 'DESCONHECIDA' for r in coleta['registros'])


def transferencia():
    d = exportacao()
    bus = deepcopy(d['rota']['trechos'][1])
    antes = deepcopy(bus)
    depois = deepcopy(bus)
    depois['metadados_provedor']['from']['stopId'] = 'P2'
    walk = dict(modal='WALK', de='Parada B', para='Parada B',
                trajeto=[[-23.56,-46.66],[-23.56,-46.66]],
                metadados_provedor={'from':{'stopId':'P2'}, 'to':{'stopId':'P2'}})
    d['rota']['trechos'] = [antes, walk, depois]
    d['rota']['quantidade_etapas_provedor'] = 3
    return d


def test_transferencia_mesma_parada_nao_e_passagem_confirmada():
    d = transferencia()
    c = criar_coleta_do_trajeto(d)
    r = c['registros'][3]
    assert r['categoria_planejamento'] == 'TRANSFERENCIA_A_CONFERIR'
    assert r['condicao'] == 'DESCONHECIDA'
    assert any('T2: transferência a conferir' in p for p in c['pendencias_planejamento'])
    assert c['contexto_trajeto']['etapas'][1]['dados_exportados'] == d['rota']['trechos'][1]


@pytest.mark.parametrize('caso', ['parada_diferente','id_ausente','vizinho_incompativel','geometria_distinta'])
def test_nao_infere_transferencia_apenas_pelo_nome(caso):
    d = transferencia()
    walk = d['rota']['trechos'][1]
    if caso == 'parada_diferente': walk['metadados_provedor']['to']['stopId'] = 'OUTRA'
    if caso == 'id_ausente': walk['metadados_provedor'] = {}
    if caso == 'vizinho_incompativel': d['rota']['trechos'][2]['metadados_provedor']['from']['stopId'] = 'OUTRA'
    if caso == 'geometria_distinta': walk['trajeto'][1] = [-23.57,-46.67]
    c = criar_coleta_do_trajeto(d)
    assert c['registros'][3]['categoria_planejamento'] == 'CAMINHADA'


def test_exportacao_antiga_mantem_origem_pendente():
    d = exportacao()
    d['rota']['trechos'][0]['de'] = 'START'
    c = criar_coleta_do_trajeto(d)
    assert 'Origem não identificada' in c['registros'][0]['descricao_local']
    assert any('origem não preservados' in p for p in c['pendencias_planejamento'])


@pytest.mark.parametrize('valor', [[], {'origem':{}}, {'origem':{'nome':'A','lat':True,'lon':-46}}])
def test_rejeita_selecao_invalida(valor):
    d = exportacao();d['contexto_selecao'] = valor
    with pytest.raises(ValueError): criar_coleta_do_trajeto(d)
