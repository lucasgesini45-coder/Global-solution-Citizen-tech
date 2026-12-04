"""Contratos simulados: alternativas, preço completo e número de imóvel."""
from copy import deepcopy
from unittest.mock import patch
import pytest
from fastapi import HTTPException
from backend.src.enderecos_api import Coordenadas, sugestoes
from backend.src.transitous_api import consultar_transitous, tarifa_da_viagem


def viagem(linha='100', duration=900):
    return {'duration': duration, 'legs': [{'mode': 'BUS', 'routeShortName': linha,
        'duration': duration, 'distance': 1000, 'from': {'name': 'A'}, 'to': {'name': 'B'},
        'legGeometry': {'points': 'vww|k@fj__xAhk@io@', 'precision': 6}}]}


def consultar(viagens):
    with patch('backend.src.transitous_api._json_http', return_value={'itineraries': viagens}) as mock:
        resposta = consultar_transitous(Coordenadas(lat=-23.55, lon=-46.63), Coordenadas(lat=-23.56, lon=-46.64), 'todos')
        assert 'withFares=true' in mock.call_args.args[0]
        return resposta


def test_tres_alternativas_distintas_sem_repetir_horario():
    resposta = consultar([viagem('100', 900), viagem('100', 1000), viagem('200', 1100), viagem('300', 1200), viagem('400', 1300)])
    assert len(resposta['alternativas']) == 3
    assert [r['tempo_min'] for r in resposta['alternativas']] == [15, 18, 20]
    assert resposta['trajeto'] == resposta['alternativas'][0]['trajeto']


def test_nao_inventa_segunda_rota():
    resposta = consultar([viagem(), viagem(duration=1000)])
    assert len(resposta['alternativas']) == 1
    assert 'menos de três' in resposta['aviso_alternativas']
    assert resposta['tarifa_centavos'] is None


def produto(valor=5.3):
    return {'name': 'Comum', 'amount': valor, 'currency': 'BRL'}


def com_tarifa(regra=None):
    v = viagem()
    v['legs'][0].update(fareTransferIndex=0, effectiveFareLegIndex=0)
    v['fareTransfers'] = [{'effectiveFareLegProducts': [[produto()]]}]
    if regra:
        v['fareTransfers'][0]['rule'] = regra
    return v


def test_tarifa_completa_e_preservacao_entrada():
    v = com_tarifa()
    original = deepcopy(v)
    assert tarifa_da_viagem(v) == 530
    assert consultar([v])['alternativas'][0]['tarifa_centavos'] == 530
    assert v == original


@pytest.mark.parametrize('regra,esperado', [('A_AB', 630), ('A_AB_B', 1160), ('AB', 100)])
def test_regras_integracao_provedor(regra, esperado):
    v = com_tarifa(regra)
    v['fareTransfers'][0]['effectiveFareLegProducts'].append([produto()])
    v['fareTransfers'][0]['transferProducts'] = [produto(1)]
    v['legs'].append({**v['legs'][0], 'effectiveFareLegIndex': 1})
    assert tarifa_da_viagem(v) == esperado


@pytest.mark.parametrize('alteracao', ['ausente', 'moeda', 'opcoes', 'inf', 'bool', 'categoria', 'parcial', 'regra'])
def test_tarifa_incerta_nao_vira_preco(alteracao):
    v = com_tarifa()
    p = v['fareTransfers'][0]['effectiveFareLegProducts'][0][0]
    if alteracao == 'ausente': v.pop('fareTransfers')
    elif alteracao == 'moeda': p['currency'] = 'USD'
    elif alteracao == 'opcoes': v['fareTransfers'][0]['effectiveFareLegProducts'][0].append(produto(9))
    elif alteracao == 'inf': p['amount'] = float('inf')
    elif alteracao == 'bool': p['amount'] = True
    elif alteracao == 'categoria': p['riderCategory'] = {'isDefaultFareCategory': False}
    elif alteracao == 'parcial': v['legs'].append({'mode': 'BUS'})
    elif alteracao == 'regra': v['fareTransfers'][0]['rule'] = 'DESCONHECIDA'
    assert tarifa_da_viagem(v) is None


def test_caminhada_sem_tarifa():
    assert tarifa_da_viagem({'legs': [{'mode': 'WALK'}]}) == 0
    assert tarifa_da_viagem({'legs': []}) is None


def test_numero_ditado_e_confirmacao_sem_alterar_cache():
    itens = [{'nome': 'Rua Mairinque, 125', 'numero': '125'}, {'nome': 'Rua Mairinque', 'numero': None}]
    with patch('backend.src.enderecos_api._buscar_cache', return_value=itens) as buscar:
        r = sugestoes('Rua Mairinque, número 125')
    buscar.assert_called_once_with('Rua Mairinque, 125')
    assert r['resultados'][0]['numero_confirmado'] is True
    assert r['resultados'][1]['aviso_numero']
    assert 'numero_solicitado' not in itens[0]


def test_numero_campo_separado():
    with patch('backend.src.enderecos_api._buscar_cache', return_value=[]) as buscar:
        sugestoes('Rua Mairinque', '125A')
    buscar.assert_called_once_with('Rua Mairinque, 125A')


def test_numero_invalido():
    with pytest.raises(HTTPException): sugestoes('Rua Mairinque', '???')


def test_nome_rua_com_numero_nao_e_numero_imovel():
    with patch('backend.src.enderecos_api._buscar_cache', return_value=[{'nome':'Rua 25 de Março'}]):
        r = sugestoes('Rua 25 de Março')
    assert r['resultados'][0]['numero_solicitado'] is None


def test_editar_numero_substitui_numero_anterior():
    with patch('backend.src.enderecos_api._buscar_cache', return_value=[]) as buscar:
        sugestoes('Rua Mairinque, 125, São Paulo', '130')
    buscar.assert_called_once_with('Rua Mairinque, 130, São Paulo')
