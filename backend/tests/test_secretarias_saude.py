"""Órgãos homônimos devem continuar distintos, sem coordenadas presumidas."""
import pytest
from fastapi import HTTPException
from backend.src.acessos_locais import buscar_acessos
from backend.src import enderecos_api as api

IDS = {'sms_sp_sede', 'ses_sp_sede'}

@pytest.mark.parametrize('q', ['secretaria de saude', 'Secretaria da Saúde', 'SECRETARIA DE SAÚDE SÃO PAULO', 'secretaria saude capital'])
def test_busca_generica_oferece_municipal_e_estadual(q):
    r = buscar_acessos(q)
    assert {x['id'] for x in r} == IDS
    assert len({x['endereco'] for x in r}) == 2
    assert all('lat' not in x and 'lon' not in x and x['coordenada_porta_confirmada'] is False for x in r)
    assert all(x['fonte'].startswith('https://') and x['data_consulta_fonte'] for x in r)

@pytest.mark.parametrize('q,esperado', [
    ('secretaria municipal saude', 'sms_sp_sede'),
    ('secretaria estadual saude', 'ses_sp_sede'),
    ('secretaria de estado da saúde', 'ses_sp_sede'),
])
def test_esfera_explicita_nao_mistura_orgao(q, esperado):
    assert [x['id'] for x in buscar_acessos(q)] == [esperado]

@pytest.mark.parametrize('q', ['secretaria de saude Osasco', 'secretaria municipal de saude, Santo André', 'secretaria de educação'])
def test_nao_substitui_outro_municipio_ou_servico(q):
    assert buscar_acessos(q) == []

@pytest.mark.parametrize('falha', [False, True])
def test_catalogo_independente_da_cobertura_do_mapa(monkeypatch, falha):
    def buscar(_):
        if falha:
            raise HTTPException(503, 'Indisponível')
        return [{'nome':'Secretaria de Saúde, Osasco','cidade':'Osasco'}]
    monkeypatch.setattr(api, '_buscar_cache', buscar)
    r = api.sugestoes('secretaria de saude', numero='')
    assert {x['id'] for x in r['acessos']} == IDS
    assert len(r['resultados']) == (0 if falha else 1)


def test_nao_busca_rua_secretaria():
    assert api._consultas_endereco('secretaria de saude') == ['secretaria de saude, São Paulo','secretaria de saude']


def test_numero_documentado_nao_e_confirmacao_do_mapa(monkeypatch):
    monkeypatch.setattr(api,'_buscar_cache',lambda _: [{'nome':'Avenida Doutor Enéas de Carvalho Aguiar','numero':None}])
    r = api.sugestoes('Avenida Doutor Enéas de Carvalho Aguiar, 188, São Paulo', numero='')
    assert r['resultados'][0]['numero_confirmado'] is False
    assert r['resultados'][0]['aviso_numero']
