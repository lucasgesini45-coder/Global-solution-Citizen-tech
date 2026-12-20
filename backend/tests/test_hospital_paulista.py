from unittest.mock import patch
from backend.src import enderecos_api as api
from backend.src.acessos_locais import buscar_acessos


def test_hospital_paulista_documentado_sem_confundir_avenida():
    r = buscar_acessos('hospital paulista')
    assert len(r) == 1
    assert r[0]['id'] == 'hospital_paulista_vila_clementino'
    assert r[0]['endereco'] == 'Rua Doutor Diogo de Faria, 780, Vila Clementino, São Paulo'
    assert 'lat' not in r[0] and r[0]['coordenada_porta_confirmada'] is False
    assert buscar_acessos('hospital santa catarina') == []
    assert buscar_acessos('hospital paulista, Osasco') == []
    assert buscar_acessos('hospital na avenida paulista') == []


def test_nome_exato_antes_da_rua_e_de_outros_nomes():
    def local(nome, rua, numero):
        return {'properties':{'name':nome,'street':rua,'housenumber':numero,'city':'São Paulo'},
                'geometry':{'coordinates':[-46.64,-23.58]}}
    itens = [local('Hospital Santa Catarina','Avenida Paulista','200'),
             local('Hospital Paulista','Rua Doutor Diogo de Faria','780')]
    with patch.object(api,'_json_http',return_value={'features':itens}), patch.object(api.time,'sleep'):
        r = api._buscar_cache.__wrapped__('Hospital Paulista')
    assert r[0]['nome_estabelecimento'] == 'Hospital Paulista'
    assert r[0]['numero'] == '780'
    assert len(r) == 2  # Mantém opções distintas, sem renomeá-las.


def test_catalogo_disponivel_quando_provedor_so_traz_santa_catarina(monkeypatch):
    monkeypatch.setattr(api,'_buscar_cache',lambda _: [{'nome':'Hospital Santa Catarina, Avenida Paulista, 200'}])
    r = api.sugestoes('Hospital Paulista',numero='')
    assert r['acessos'][0]['id'] == 'hospital_paulista_vila_clementino'
    assert r['resultados'][0]['nome'].startswith('Hospital Santa Catarina')


def test_busca_explicita_nao_prioriza_capital_de_outro_municipio():
    itens = [{'properties':{'name':'Hospital Paulista','city':cidade},
              'geometry':{'coordinates':[-46.64,-23.58]}} for cidade in ('Osasco','São Paulo')]
    with patch.object(api,'_json_http',return_value={'features':itens}), patch.object(api.time,'sleep'):
        r = api._buscar_cache.__wrapped__('Hospital Paulista, Osasco')
    assert r[0]['cidade'] == 'Osasco'
