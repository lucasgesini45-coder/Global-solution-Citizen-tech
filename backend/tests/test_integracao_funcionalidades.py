from backend.src.transitous_api import horarios_onibus
from backend.src.api import app

def test_modulos_restaurados():
    # OpenAPI resolve os routers incluídos sem depender da estrutura interna do FastAPI.
    caminhos = app.openapi()["paths"]
    operacoes = {
        "/horarios/onibus": "post",
        "/agente/perguntas-academicas": "get",
        "/rotas/reais": "post",
    }
    for caminho, metodo in operacoes.items():
        assert caminho in caminhos, f"Endpoint ausente: {caminho}"
        assert metodo in caminhos[caminho], f"Método ausente: {metodo.upper()} {caminho}"

def test_horarios_preservam_identificadores_e_nao_inventam():
    v={"legs":[{"mode":"BUS","routeShortName":"702U","agencyId":"sp","headsign":"Centro","from":{"stopId":"A"},"to":{"stopId":"B"}}]}
    h=horarios_onibus(v)[0]
    assert h["ponto_id"]=="A" and h["desembarque_id"]=="B"
    assert h["partida"] is None and h["tempo_real"] is False
