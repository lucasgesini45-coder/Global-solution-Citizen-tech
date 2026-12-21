from copy import deepcopy
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse
from backend.src import enderecos_api as api


def ponto(nome, fonte='OpenStreetMap/Photon', lon=-46.65):
    return dict(nome=nome+', São Paulo', nome_estabelecimento=nome,
                cidade='São Paulo', lat=-23.56, lon=lon, fonte=fonte)


def catalogo(*pontos):
    return dict(resultados=list(pontos), acessos=[], status='DISPONIVEL')


def test_shopping_nao_e_ocultado_por_clinica_no_tatuape():
    saude = catalogo(ponto('DR CONSULTA SHOPPING TATUAPE', 'CNES / Ministério da Saúde'))
    shopping = ponto('Shopping Cidade São Paulo')
    gerais = [ponto('Shopping Metrô Tatuapé'), shopping]
    original = deepcopy((saude, gerais))
    with patch.object(api, 'buscar_saude', return_value=saude), patch.object(api, '_buscar_cache', return_value=gerais) as rede:
        r = api.sugestoes('Shopping Cidade São Paulo', '')
    rede.assert_called_once()
    assert r['resultados'][0]['nome_estabelecimento'] == 'Shopping Cidade São Paulo'
    assert len(r['resultados']) == 3
    assert (saude, gerais) == original
    assert 'CNES' in r['fonte'] and 'Photon' in r['fonte']


def test_nome_abreviado_prioriza_frase_e_mantem_fontes():
    saude = catalogo(ponto('UBS CIDADE JULIA', 'CNES / Ministério da Saúde'))
    gerais = [ponto('Cidade Ademar'), ponto('Shopping Cidade São Paulo')]
    with patch.object(api, 'buscar_saude', return_value=saude), patch.object(api, '_buscar_cache', return_value=gerais):
        r = api.sugestoes('Cidade São Paulo', '')
    assert r['resultados'][0]['nome_estabelecimento'] == 'Shopping Cidade São Paulo'
    assert len(r['resultados']) == 3


def test_saude_sem_coordenada_nao_bloqueia_mapa():
    saude = catalogo()
    saude['acessos'] = [{'id': 'sem_ponto', 'nome': 'Clínica'}]
    with patch.object(api, 'buscar_saude', return_value=saude), patch.object(api, '_buscar_cache', return_value=[ponto('Shopping Cidade São Paulo')]) as rede:
        r = api.sugestoes('Shopping Cidade São Paulo', '')
    rede.assert_called_once()
    assert r['resultados'] and r['acessos']


def test_hospital_exato_continua_primeiro():
    saude = catalogo(ponto('HOSPITAL PAULISTA', 'CNES / Ministério da Saúde'))
    with patch.object(api, 'buscar_saude', return_value=saude), patch.object(api, '_buscar_cache', return_value=[ponto('Hospital Santa Catarina')]):
        r = api.sugestoes('Hospital Paulista', '')
    assert r['resultados'][0]['nome_estabelecimento'] == 'HOSPITAL PAULISTA'


def test_nome_encontrado_depois_dos_primeiros_dez_e_priorizado():
    api._buscar_cache.cache_clear()
    features = [{'properties': {'name': 'Cidade exemplo '+str(i), 'city': 'São Paulo'},
                 'geometry': {'coordinates': [-46.64-i/1000, -23.55]}} for i in range(22)]
    features.append({'properties': {'name': 'Shopping Cidade São Paulo', 'city': 'São Paulo'},
                     'geometry': {'coordinates': [-46.65279, -23.56358]}})
    with patch.object(api, '_json_http', return_value={'features': features}) as http:
        r = api._buscar_cache('Cidade São Paulo')
    params = parse_qs(urlparse(http.call_args.args[0]).query)
    assert params['limit'] == ['40']
    assert params['bbox'] == ['-47.4,-24.2,-45.8,-23.0']
    assert r[0]['nome_estabelecimento'] == 'Shopping Cidade São Paulo'
    assert len(r) == 20
    api._buscar_cache.cache_clear()


def test_resultados_iguais_nao_se_repetem():
    p = ponto('Shopping Cidade São Paulo')
    assert len(api._combinar_resultados('Shopping Cidade São Paulo', [p], [p])) == 1
