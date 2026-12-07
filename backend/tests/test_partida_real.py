from datetime import datetime
from unittest.mock import patch
from backend.src.enderecos_api import Coordenadas
from backend.src.transitous_api import consultar_transitous
from fastapi import HTTPException
import pytest

def test_partida_e_modal_rail():
    a=Coordenadas(lat=-23.55,lon=-46.63)
    b=Coordenadas(lat=-23.56,lon=-46.64)
    geom={"points":"vww|k@fj__xAhk@io@","precision":6}
    with patch("backend.src.transitous_api._json_http",return_value={"itineraries":[{"duration":600,"legs":[{"mode":"RAIL","duration":600,"legGeometry":geom}]}]}) as http:
        r=consultar_transitous(a,b,"todos",partida=datetime.fromisoformat("2026-12-12T10:00:00-03:00"))
    assert "time=" in http.call_args.args[0]
    assert "REGIONAL_RAIL%2CRAIL" in http.call_args.args[0]
    assert r["etapas"][0]["modal"]=="RAIL"

def test_todos_rejeita_so_caminhada():
    a=Coordenadas(lat=-23.55,lon=-46.63)
    b=Coordenadas(lat=-23.56,lon=-46.64)
    geom={"points":"vww|k@fj__xAhk@io@","precision":6}
    with patch("backend.src.transitous_api._json_http",return_value={"itineraries":[{"duration":600,"legs":[{"mode":"WALK","duration":600,"legGeometry":geom}]}]}):
        with pytest.raises(HTTPException) as e:
            consultar_transitous(a,b,"todos")
    assert e.value.status_code==404
