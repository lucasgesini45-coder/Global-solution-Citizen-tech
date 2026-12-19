import importlib
import pytest
from fastapi.testclient import TestClient
from backend.src import api

@pytest.fixture
def cliente(monkeypatch):
    with monkeypatch.context() as m:
        m.setenv('CITIZEN_CORS_ORIGINS', ' http://192.168.0.18:8081/ , , *')
        importlib.reload(api)
        with TestClient(api.app) as client:
            yield client
    importlib.reload(api)


def test_iphone_origem_autorizada(cliente):
    origem='http://192.168.0.18:8081'
    r=cliente.get('/health',headers={'Origin':origem})
    assert r.status_code==200
    assert r.headers['access-control-allow-origin']==origem
    r=cliente.options('/rotas/reais',headers={'Origin':origem,'Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'content-type'})
    assert r.status_code==200
    assert r.headers['access-control-allow-origin']==origem

@pytest.mark.parametrize('origem',['http://192.168.0.19:8081','https://example.org','http://192.168.0.18:9999'])
def test_outra_origem_nao_autorizada(cliente,origem):
    r=cliente.get('/health',headers={'Origin':origem})
    assert 'access-control-allow-origin' not in r.headers


def test_localhost_preservado(cliente):
    r=cliente.get('/health',headers={'Origin':'http://localhost:8081'})
    assert r.headers['access-control-allow-origin']=='http://localhost:8081'
