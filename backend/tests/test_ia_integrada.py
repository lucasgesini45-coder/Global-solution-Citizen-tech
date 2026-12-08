"""Regressões da integração entre o classificador e o agente cidadão."""
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.src.api import app
from backend.src.assistente.previsao import Previsao

client = TestClient(app)


def test_privacidade_do_app_informa_politica_real_sem_depender_do_classificador():
    with patch("backend.src.agente_api.preparar_modelo") as modelo, patch(
        "backend.src.agente_api.historico_ia.conectar"
    ) as banco:
        for pergunta in ("O app guarda minhas perguntas?", "O chat armazena minhas conversas?"):
            r = client.post("/agente/conversar", json={"pergunta": pergunta})
            assert r.status_code == 200
            resposta = r.json()
            assert resposta["origem_resposta"] == "orientacao_do_app"
            assert resposta["fontes"] == []
            assert resposta["historico"]["status"] == "desativado"
            assert "Sem consentimento" in resposta["resposta"]
            assert "30 dias" in resposta["resposta"]
            assert "perguntas públicas predefinidas" in resposta["resposta"]
            assert "excluir a sessão" in resposta["resposta"]
        modelo.assert_not_called()
        banco.assert_not_called()


def test_classificador_ainda_aceita_tema_historico_privacidade():
    previsao = Previsao("Orientação de privacidade.", "H05", "historico_privacidade", 0.9)
    with patch("backend.src.agente_api.carregar", return_value=[]), patch(
        "backend.src.agente_api.consultar_documentos",
        return_value={"origem_resposta": "sem_resposta_verificada", "fontes": []}
    ), patch("backend.src.agente_api.responder", return_value={"status": "sem_resposta"}), patch(
        "backend.src.agente_api.preparar_modelo", return_value=object()
    ), patch("backend.src.agente_api.prever", return_value=previsao) as classificar:
        r = client.post("/agente/conversar", json={"pergunta": "O aplicativo mantém minhas dúvidas?"})
    assert r.status_code == 200
    classificar.assert_called_once()
    resposta = r.json()
    assert resposta["origem_resposta"] == "classificador_academico"
    assert resposta["resposta"] == previsao.resposta
    assert resposta["fontes"] == []
    assert resposta["historico"]["status"] == "desativado"


def test_gps_e_horarios_do_app():
    for pergunta, esperado in [
        ("Como desativar GPS no app?", "Desativar GPS"),
        ("Como ativar GPS no aplicativo?", "Ativar GPS"),
        ("Como funciona o assistente de viagem?", "Assistente de viagem"),
        ("Como vejo os horários de ônibus no aplicativo?", "Horários dos ônibus"),
    ]:
        r = client.post("/agente/conversar", json={"pergunta": pergunta})
        assert r.status_code == 200
        assert r.json()["origem_resposta"] == "orientacao_do_app"
        assert esperado in r.json()["resposta"]


def test_pergunta_externa_nao_dispara_classificador_de_app():
    with patch("backend.src.agente_api.preparar_modelo") as modelo:
        r = client.post("/agente/conversar", json={"pergunta": "Qual benefício de gratuidade em outro país posso pedir no app?"})
    assert r.status_code == 200
    modelo.assert_not_called()


def test_caminhada_solicitada_no_chat():
    with patch("backend.src.agente_api.rota_real", return_value={"trechos":[]}) as motor:
        r = client.post("/agente/conversar", json={
            "pergunta":"Como chegar a pé?", "origem":{"lat":-23.55,"lon":-46.63},
            "destino":{"lat":-23.56,"lon":-46.64}})
    assert r.status_code == 200
    assert motor.call_args.args[0].modal == "ape"


def test_contexto_cartao_comum_nao_escolhe_primeiro_registro():
    with patch("backend.src.agente_api.consultar_documentos", return_value={"origem_resposta": "documento_oficial", "resposta": "Orientação", "fontes": []}) as busca:
        r = client.post("/agente/conversar", json={"pergunta": "E a segunda via?", "tema_contexto": "cartao_comum"}).json()
    assert busca.call_args.args[0] == "Quanto custa a segunda via do Bilhete Único?"
    assert r["tema_contexto"] == "cartao_comum"


def test_contexto_pcd_nao_sobrescreve_outro_beneficio():
    with patch("backend.src.agente_api.consultar_documentos", return_value={"origem_resposta": "documento_oficial", "resposta": "Orientação", "fontes": []}) as busca:
        client.post("/agente/conversar", json={"pergunta": "Quais documentos para passe livre interestadual?", "tema_contexto": "gratuidade_pcd"})
    assert busca.call_args.args[0] == "Quais documentos para passe livre interestadual?"


def test_saudacao_alternativa_e_agradecimento_preserva_contexto():
    assert "Olá" in client.post("/agente/conversar", json={"pergunta": "E aí?"}).json()["resposta"]
    r = client.post("/agente/conversar", json={"pergunta": "Muito obrigado!", "tema_contexto": "rota"}).json()
    assert r["tema_contexto"] == "rota"


def test_rota_mista_contextual_preserva_motor_e_geometria():
    rota = {"trechos": [{"modal": "WALK", "de": "A", "para": "B", "transferencia_interna": None}], "trajeto": [[-23.55,-46.63],[-23.56,-46.64]]}
    with patch("backend.src.agente_api.rota_real", return_value=rota) as motor:
        r = client.post("/agente/conversar", json={"pergunta":"E de ônibus e metrô?", "tema_contexto":"rota", "modal":"onibus", "origem":{"lat":-23.55,"lon":-46.63},"destino":{"lat":-23.56,"lon":-46.64}})
    assert r.status_code == 200
    assert motor.call_args.args[0].modal == "todos"
    assert r.json()["rota"] == rota


def test_planejamento_economico_sem_inventar_tarifa():
    r = client.post("/agente/conversar", json={"pergunta": "Como funciona o planejamento econômico?"}).json()
    assert r["origem_resposta"] == "orientacao_do_app"
    assert "desconhecidos" in r["resposta"]
