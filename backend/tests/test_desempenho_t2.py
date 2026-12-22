from datetime import datetime, timezone
from unittest.mock import patch
from fastapi import HTTPException
from fastapi.testclient import TestClient
import pytest

from backend.src.api import app
from backend.src.cache_ttl import CacheTTL
from backend.src.enderecos_api import Coordenadas
from backend.src import transitous_api
from backend.src.transitous_api import consultar_transitous


def test_cache_ttl_expiracao():
    tempo = [100.0]
    with patch("backend.src.cache_ttl.time.monotonic", side_effect=lambda: tempo[0]):
        cache = CacheTTL(ttl_segundos=30, max_entradas=4)
        cache.guardar("k1", {"ok": True})
        assert cache.obter("k1") == {"ok": True}
        tempo[0] = 129.9
        assert cache.obter("k1") == {"ok": True}
        tempo[0] = 130.0
        assert cache.obter("k1") is None


def test_cache_ttl_limite_entradas():
    cache = CacheTTL(ttl_segundos=30, max_entradas=2)
    cache.guardar("a", 1)
    cache.guardar("b", 2)
    assert cache.obter("a") == 1  # promove 'a' como mais recente
    cache.guardar("c", 3)  # remove 'b'
    assert cache.obter("b") is None
    assert cache.obter("a") == 1
    assert cache.obter("c") == 3


def test_falha_provedor_nao_armazenada():
    p = Coordenadas(lat=-23.55, lon=-46.63)
    itinerario = {
        "duration": 600,
        "legs": [
            {
                "mode": "WALK",
                "from": {"name": "A"},
                "to": {"name": "B"},
                "startTime": "2026-12-07T12:00:00Z",
                "endTime": "2026-12-07T12:10:00Z",
                "duration": 600,
                "distance": 500,
                "legGeometry": {"points": "vww|k@fj__xAhk@io@", "precision": 6},
            }
        ],
    }
    efeitos = [HTTPException(status_code=503, detail="timeout"), {"direct": [itinerario]}]
    with patch("backend.src.transitous_api._json_http", side_effect=efeitos) as mock_http:
        with pytest.raises(HTTPException):
            consultar_transitous(p, p, "ape")
        res = consultar_transitous(p, p, "ape")
        assert res["tipo"] == "rota_real"
        assert mock_http.call_count == 2


def test_falha_provedor_horarios_nao_armazenada():
    client = TestClient(app)
    payload = {
        "ponto_id": "stop_1",
        "codigo_linha": "175T-10",
        "operadora_id": "SPTRANS",
        "sentido": "Centro",
        "desembarque_id": "stop_2",
    }
    with patch("backend.src.horarios_api._json_http", side_effect=[{"invalido": True}, {"stopTimes": []}]):
        r1 = client.post("/horarios/onibus", json=payload)
        assert r1.status_code == 503
        r2 = client.post("/horarios/onibus", json=payload)
        assert r2.status_code == 200
        assert "obtido_em" in r2.json()


def test_horarios_cache_preserva_obtido_em_e_atualiza_consultado_em():
    client = TestClient(app)
    t1 = datetime(2026, 12, 7, 11, 0, 0, tzinfo=timezone.utc)
    t2 = datetime(2026, 12, 7, 11, 0, 10, tzinfo=timezone.utc)
    payload = {
        "ponto_id": "stop_1",
        "codigo_linha": "175T-10",
        "operadora_id": "SPTRANS",
        "sentido": "Centro",
        "desembarque_id": "stop_2",
        "dia": "2026-12-07",
    }
    stoptimes = {
        "stopTimes": [
            {
                "mode": "BUS",
                "agencyId": "SPTRANS",
                "routeShortName": "175T-10",
                "headsign": "Centro",
                "tripId": "T1",
                "realTime": False,
                "place": {
                    "stopId": "stop_1",
                    "scheduledDeparture": "2026-12-07T11:00:05Z",
                    "departure": "2026-12-07T11:00:05Z",
                },
                "nextStops": [{"stopId": "stop_2"}],
            }
        ]
    }
    with patch("backend.src.horarios_api._json_http", return_value=stoptimes) as mock_http:
        with patch("backend.src.horarios_api.datetime", wraps=datetime) as mock_dt:
            mock_dt.now.return_value = t1
            r1 = client.post("/horarios/onibus", json=payload).json()
            mock_dt.now.return_value = t2
            r2 = client.post("/horarios/onibus", json=payload).json()
    assert mock_http.call_count == 1
    assert r1["obtido_em"] == t1.isoformat()
    assert r2["obtido_em"] == t1.isoformat()
    assert r2["consultado_em"] == t2.isoformat()
    assert r1["proxima"] is not None
    assert r2["proxima"] is None


def test_resposta_comprimida_gzip():
    client = TestClient(app)
    grafo_grande = {"temas": ["x" * 1200]}
    with patch("backend.src.api.GRAFO", grafo_grande):
        resp = client.get("/temas", headers={"Accept-Encoding": "gzip"})
    assert resp.status_code == 200
    assert resp.headers.get("content-encoding") == "gzip"


def test_decodificar_polilinha_chamada_uma_vez_por_etapa():
    p = Coordenadas(lat=-23.55, lon=-46.63)
    geom = {"points": "vww|k@fj__xAhk@io@", "precision": 6}
    itinerario = {
        "duration": 900,
        "legs": [
            {
                "mode": "WALK",
                "from": {"name": "A"},
                "to": {"name": "B"},
                "startTime": "2026-12-07T12:00:00Z",
                "endTime": "2026-12-07T12:05:00Z",
                "duration": 300,
                "distance": 250,
                "legGeometry": geom,
            },
            {
                "mode": "BUS",
                "routeShortName": "175T-10",
                "from": {"name": "B"},
                "to": {"name": "C"},
                "startTime": "2026-12-07T12:05:00Z",
                "endTime": "2026-12-07T12:15:00Z",
                "duration": 600,
                "distance": 3000,
                "legGeometry": geom,
            },
        ],
    }
    with patch("backend.src.transitous_api._json_http", return_value={"itineraries": [itinerario]}):
        with patch("backend.src.transitous_api.decodificar_polilinha", wraps=transitous_api.decodificar_polilinha) as spy:
            res = consultar_transitous(p, p, "onibus")
    assert len(res["etapas"]) == 2
    assert spy.call_count == 2
