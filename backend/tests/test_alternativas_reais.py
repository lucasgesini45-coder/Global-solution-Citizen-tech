from unittest.mock import patch
from backend.src.enderecos_api import Coordenadas, RotaRealPedido, rota_real
from backend.src.transitous_api import consultar_transitous

def test_alternativas_distintas_sem_duplicar():
    geom = {"points":"vww|k@fj__xAhk@io@","precision":6}
    def viagem(duracao, linha):
        return {"duration":duracao,"legs":[{"mode":"BUS","duration":duracao,
                "routeShortName":linha,"legGeometry":geom}]}
    a,b=viagem(600,"A"),viagem(900,"B")
    with patch("backend.src.transitous_api._json_http",return_value={"itineraries":[a,a,b]}):
        rota=consultar_transitous(Coordenadas(lat=-23.55,lon=-46.63),
             Coordenadas(lat=-23.56,lon=-46.64),"onibus")
    assert len(rota["alternativas"])==2
    assert rota["alternativas"][0]["duracao_segundos"]==600
    assert rota["alternativas"][1]["baldeacoes"]==0

def test_comparacao_exclui_tarifa_desconhecida():
    alternativas=[{"duracao_segundos":600,"caminhada_m":None,"baldeacoes":0,
                   "etapas":[{"modal":"BUS","operador":"Outro"}]},
                  {"duracao_segundos":900,"caminhada_m":100,"baldeacoes":0,
                   "etapas":[{"modal":"WALK"}]}]
    with patch("backend.src.transitous_api.consultar_transitous",
               return_value={**alternativas[0],"alternativas":alternativas}):
        resposta=rota_real(RotaRealPedido(origem={"lat":-23.55,"lon":-46.63},
                         destino={"lat":-23.56,"lon":-46.64},modal="todos"))
    a,b=resposta["alternativas"]
    assert "mais_rapido" in a["classificacoes"]
    assert "mais_economico" not in a["classificacoes"]
    assert "menos_caminhada" not in a["classificacoes"]
    assert "mais_economico" in b["classificacoes"]
    assert "menos_caminhada" in b["classificacoes"]
