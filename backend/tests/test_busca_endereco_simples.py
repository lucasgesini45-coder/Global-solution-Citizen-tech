"""Busca assistida, sem inventar localidades ou resultados."""
from urllib.parse import parse_qs, urlparse
from unittest.mock import patch
import pytest
from fastapi import HTTPException
from backend.src.enderecos_api import _buscar_cache, _consultas_endereco


def local(nome, bairro, cidade='São Paulo', lon=-46.64):
    return {'properties':{'name':nome,'district':bairro,'city':cidade},
            'geometry':{'coordinates':[lon,-23.58]}}


@pytest.fixture(autouse=True)
def limpar_cache():
    _buscar_cache.cache_clear()
    with patch('backend.src.enderecos_api.time.sleep'):
        yield
    _buscar_cache.cache_clear()


def test_nome_simples_encontra_rua_ausente_na_consulta_original():
    chamadas=[]
    rua=local('Rua Mairinque','Vila Mariana')
    def resposta(url):
        termo=parse_qs(urlparse(url).query)['q'][0]
        chamadas.append(termo)
        return {'features':[rua] if termo=='Rua Mairinque, São Paulo' else [local('Mairinque','Centro','Mairinque',-47.1)]}
    with patch('backend.src.enderecos_api._json_http',side_effect=resposta):
        r=_buscar_cache('Mairinque')
        assert _buscar_cache('Mairinque')==r
    assert r[0]['nome']=='Rua Mairinque, Vila Mariana, São Paulo'
    assert len(chamadas)==3
    assert r[0]['numero'] is None


def test_bairros_homonimos_preservados_sem_duplicar():
    vila=local('Rua Mairinque','Vila Mariana')
    mandaqui=local('Rua Mairinque','Mandaqui',lon=-46.63)
    with patch('backend.src.enderecos_api._json_http',return_value={'features':[vila,mandaqui,vila]}):
        r=_buscar_cache('Mairinque')
    assert [x['bairro'] for x in r]==['Vila Mariana','Mandaqui']


def test_localidade_explicita_nao_e_trocada():
    assert _consultas_endereco('Rua Mairinque, Santo André')==['Rua Mairinque, Santo André']


def test_hospital_nao_e_transformado_em_rua():
    assert _consultas_endereco('Hospital Einstein')==['Hospital Einstein, São Paulo','Hospital Einstein']


def test_resultado_parcial_preservado_se_busca_complementar_falhar():
    with patch('backend.src.enderecos_api._json_http',side_effect=[{'features':[local('Rua Mairinque','Vila Mariana')]},HTTPException(503,'Indisponível'),HTTPException(503,'Indisponível')]):
        assert len(_buscar_cache('Mairinque'))==1


def test_falha_total_nao_vira_nenhum_endereco():
    with patch('backend.src.enderecos_api._json_http',side_effect=HTTPException(503,'Indisponível')):
        with pytest.raises(HTTPException): _buscar_cache('Mairinque')


def test_consulta_nao_inventa_resultado():
    with patch('backend.src.enderecos_api._json_http',return_value={'features':[]}):
        assert _buscar_cache('Nome inexistente')==[]
