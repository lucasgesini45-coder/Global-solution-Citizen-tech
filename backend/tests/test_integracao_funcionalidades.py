from backend.src.transitous_api import horarios_onibus
from backend.src.api import app

def test_modulos_restaurados():
    caminhos={r.path for r in app.routes}
    assert {"/horarios/onibus","/agente/perguntas-academicas","/rotas/reais"} <= caminhos

def test_horarios_preservam_identificadores_e_nao_inventam():
    v={"legs":[{"mode":"BUS","routeShortName":"702U","agencyId":"sp","headsign":"Centro","from":{"stopId":"A"},"to":{"stopId":"B"}}]}
    h=horarios_onibus(v)[0]
    assert h["ponto_id"]=="A" and h["desembarque_id"]=="B"
    assert h["partida"] is None and h["tempo_real"] is False
