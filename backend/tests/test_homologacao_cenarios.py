from backend.tests.homologacao.consultar_viagens import candidatos, categoria_compativel
from unittest.mock import patch

def test_se_e_terminal_embu_usam_pontos_documentados():
    assert candidatos("Estação Sé, São Paulo")[0]["lat"] == -23.5505
    assert candidatos("Terminal Rodoviário de Embu Guaçu, Embu-Guaçu")[0]["lat"] == -23.83233

def test_rejeita_estacao_errada():
    with patch("backend.tests.homologacao.consultar_viagens.enderecos_api._buscar_cache",return_value=[{"nome":"Estação Morumbi, São Paulo"}]):
        assert candidatos("Estação Pinheiros, São Paulo") == []

def test_categoria_nao_confunde_onibus_metropolitano_com_municipal():
    rota={"etapas":[{"modal":"BUS","operador":"ARTESP"}]}
    assert not categoria_compativel(rota,"municipal")
    assert categoria_compativel(rota,"intermunicipal")
