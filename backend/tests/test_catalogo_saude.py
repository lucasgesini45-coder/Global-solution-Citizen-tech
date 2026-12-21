import io
import json
import sqlite3
import zipfile
from pathlib import Path
from unittest.mock import patch
import pytest
from backend.src.importar_cnes import importar, ler_array
from backend.src.catalogo_saude import buscar_saude
from backend.src import enderecos_api as api


def registro(codigo='123', **dados):
    return {'CO_CNES':codigo,'CO_IBGE':'355030','NO_FANTASIA':'HOSPITAL PAULISTA',
            'CO_MOTIVO_DESAB':'','NO_LOGRADOURO':'RUA DOUTOR DIOGO DE FARIA',
            'NU_ENDERECO':'780','NO_BAIRRO':'VILA CLEMENTINO',
            'NU_LATITUDE':'-23.5952','NU_LONGITUDE':'-46.6444',**dados}


def zipar(tmp_path, registros):
    path=tmp_path/'fonte.zip'
    with zipfile.ZipFile(path,'w') as z: z.writestr('fonte.json',json.dumps(registros))
    return path


@pytest.fixture
def banco(tmp_path):
    path=tmp_path/'cnes.sqlite3'
    importar(zipar(tmp_path,[registro(),registro('124',NO_FANTASIA='HOSPITAL SANTA CATARINA',NO_LOGRADOURO='AVENIDA PAULISTA',NU_ENDERECO='200')]),path)
    return path


def test_filtro_municipio_desativacao_e_coordenadas(tmp_path):
    fonte=[registro(),registro('124',CO_IBGE='354870'),registro('125',CO_MOTIVO_DESAB='01'),
           registro('126',NU_LATITUDE='0',NU_LONGITUDE='0'),registro('127',NU_LATITUDE='NaN'),
           registro('128',NU_LONGITUDE='-43.2'),registro('129',NO_LOGRADOURO='')]
    path=tmp_path/'base.sqlite3';r=importar(zipar(tmp_path,fonte),path)
    assert r == {'lidos':7,'outros_municipios':1,'com_motivo_desativacao':1,'importados':4,
                 'com_coordenada':1,'sem_coordenada_utilizavel':3,'cadastro_incompleto':1}
    busca=buscar_saude('hospital paulista',caminho=path)
    assert len(busca['resultados'])==1 and len(busca['acessos'])==3
    assert all('lat' not in a for a in busca['acessos'])


@pytest.mark.parametrize('consulta',['Hospital Paulista','HOSPITAL PAULISTA','Hosp. Paulista','hospital paul','hospital paulsita'])
def test_nome_antes_de_avenida_e_erro_de_digitacao(banco,consulta):
    r=buscar_saude(consulta,caminho=banco)['resultados']
    assert r[0]['cnes']=='0000123'
    assert 'CNES' in r[0]['aviso_localizacao']
    assert not r[0]['coordenada_porta_confirmada']
    if consulta.endswith('paulsita'):
        assert r[0]['correspondencia_aproximada']
        assert 'Nome semelhante' in r[0]['aviso_localizacao']


def test_numero_e_localidade_explicitos(banco):
    assert not buscar_saude('Hospital Paulista Osasco',caminho=banco)['resultados']
    assert not buscar_saude('Hospital Paulista',numero='999',caminho=banco)['resultados']
    assert buscar_saude('Rua Dr Diogo de Faria 780',caminho=banco)['resultados'][0]['cnes']=='0000123'


def test_banco_ausente_e_corrompido_nao_cria_arquivo(tmp_path):
    path=tmp_path/'ausente.sqlite3'
    assert buscar_saude('Hospital Paulista',caminho=path)['status']=='NAO_INSTALADO'
    assert not path.exists()
    path.write_text('quebrado')
    assert buscar_saude('Hospital Paulista',caminho=path)['status']=='INDISPONIVEL'


@pytest.mark.parametrize('texto',['[{','[{},]','{}','[{}] lixo','[1]','[{} {}]'])
def test_json_invalido_rejeitado(texto):
    with pytest.raises(ValueError): list(ler_array(io.StringIO(texto)))


def test_array_em_blocos_pequenos():
    class Blocos(io.StringIO):
        def read(self,n=-1): return super().read(min(n,3))
    assert list(ler_array(Blocos(' [ {"nome": "Saúde"}, {"n":2} ] ')))==[{'nome':'Saúde'},{'n':2}]


@pytest.mark.parametrize('registros',[[],[registro(CO_IBGE='999999')],[registro(),registro()], [{}]])
def test_importacao_falha_preserva_anterior(tmp_path,banco,registros):
    anterior=banco.read_bytes()
    with pytest.raises(ValueError): importar(zipar(tmp_path,registros),banco)
    assert banco.read_bytes()==anterior


def test_importacao_nao_armazena_contatos_ou_documentos_pessoais(tmp_path):
    path=tmp_path/'base.sqlite3'
    importar(zipar(tmp_path,[registro(NO_EMAIL='privado@exemplo',NU_CNPJ='123456',NU_TELEFONE='9999')]),path)
    with sqlite3.connect(path) as db:
        colunas=[r[1] for r in db.execute('PRAGMA table_info(estabelecimentos)')]
    assert colunas==['cnes','nome','rua','numero','bairro','lat','lon']
    assert b'privado@exemplo' not in path.read_bytes()


def test_api_preserva_cnes_e_numero_quando_photon_falha(banco,monkeypatch):
    monkeypatch.setenv('CITIZEN_CNES_DB',str(banco))
    with patch.object(api,'_buscar_cache',side_effect=api.HTTPException(503, 'Indisponível')):
        r=api.sugestoes('Hospital Paulista',numero='780')
    assert r['fonte']=='CNES / Ministério da Saúde'
    assert 'incompleta' in r['aviso']
    ponto=r['resultados'][0]
    assert ponto['numero_confirmado'] is True
    assert ponto['coordenada_porta_confirmada'] is False
    assert 'CNES' in ponto['aviso_localizacao']


def test_api_sem_match_mantem_busca_geral(banco,monkeypatch):
    monkeypatch.setenv('CITIZEN_CNES_DB',str(banco))
    with patch.object(api,'_buscar_cache',return_value=[{'nome':'Rua Mairinque'}]) as externo:
        r=api.sugestoes('Rua Mairinque',numero='')
    externo.assert_called_once()
    assert r['resultados'][0]['nome']=='Rua Mairinque'


def test_api_sem_coordenada_nao_inventa_ponto(tmp_path,monkeypatch):
    path=tmp_path/'base.sqlite3'
    importar(zipar(tmp_path,[registro(NU_LATITUDE='',NU_LONGITUDE='')]),path)
    monkeypatch.setenv('CITIZEN_CNES_DB',str(path))
    with patch.object(api,'_buscar_cache',side_effect=api.HTTPException(503, 'Indisponível')):
        r=api.sugestoes('Hospital Paulista',numero='')
    assert r['resultados']==[]
    assert any(a['id']=='cnes_0000123' for a in r['acessos'])


def test_consulta_nao_executa_operadores_sql_fts(banco):
    assert not buscar_saude('hospital OR 1 DROP TABLE',caminho=banco)['resultados']
    assert buscar_saude('Hospital Paulista',caminho=banco)['resultados']


def test_atualizacao_e_atomicidade_e_busca_sem_cache_antigo(tmp_path,banco):
    assert buscar_saude('hospital paulsita',caminho=banco)['resultados']
    importar(zipar(tmp_path,[registro(NO_FANTASIA='CLINICA NOVA')]),banco)
    assert not buscar_saude('hospital paulsita',caminho=banco)['resultados']
    assert buscar_saude('clinica nova',caminho=banco)['resultados']


def test_endereco_sem_coordenada_pode_consultar_provedor(tmp_path,monkeypatch):
    path=tmp_path/'base.sqlite3'
    importar(zipar(tmp_path,[registro(NU_LATITUDE='',NU_LONGITUDE='')]),path)
    monkeypatch.setenv('CITIZEN_CNES_DB',str(path))
    with patch.object(api,'_buscar_cache',return_value=[{'nome':'Rua Doutor Diogo de Faria, 780','numero':'780'}]) as externo:
        r=api.sugestoes('Rua Doutor Diogo de Faria, 780, São Paulo',numero='')
    externo.assert_called_once()
    assert r['resultados'][0]['numero_confirmado']
    assert r['fonte']=='OpenStreetMap/Photon'
