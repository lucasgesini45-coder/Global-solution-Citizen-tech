import pytest
from backend.tests.homologacao.conferir_caminhadas import conferir_etapa, distancia

def test_distancia_equador():
    assert distancia([0,0],[0,1])==pytest.approx(111194.9266)

def test_preserva_lacuna_sem_zero_ficticio():
    r=conferir_etapa({"trajeto":[],"distancia_m":None})
    assert r["comprimento_geometria_m"] is None and r["diferenca_m"] is None

def test_zero_informado_distinto_de_ausencia():
    r=conferir_etapa({"trajeto":[[0,0],[0,0]],"distancia_m":0})
    assert r["comprimento_geometria_m"]==0 and r["diferenca_m"]==0

def test_coordenada_invalida():
    with pytest.raises(ValueError): distancia([91,0],[0,0])
