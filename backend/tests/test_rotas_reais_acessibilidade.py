"""Contrato real: sem fonte verificada, não recomendar percurso sem degraus.

Provedores são isolados: estes testes não acessam serviços externos nem
atestam a acessibilidade física de qualquer local.
"""
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from backend.src.api import app

client = TestClient(app)


def pedido(modal="ape"):
    return {
        "origem": {"lat": -23.55, "lon": -46.63},
        "destino": {"lat": -23.56, "lon": -46.64},
        "modal": modal,
        "evitar_escadas": True,
    }


@pytest.mark.parametrize("modal", ["ape", "onibus", "ferroviario", "todos"])
@pytest.mark.parametrize("chave_ors", ["", "chave-simulada"])
def test_exigencia_bloqueia_provedores_e_fallback(modal, chave_ors, monkeypatch):
    monkeypatch.setenv("ORS_API_KEY", chave_ors)
    with patch("backend.src.transitous_api.consultar_transitous") as transitous, patch(
        "backend.src.enderecos_api._json_http"
    ) as ors:
        resposta = client.post("/rotas/reais", json=pedido(modal))

    assert resposta.status_code == 409
    assert resposta.headers["X-Codigo-Erro"] == "acessibilidade_nao_confirmada"
    assert "Nenhuma rota foi recomendada" in resposta.json()["detail"]
    assert "trajeto" not in resposta.json()
    transitous.assert_not_called()
    ors.assert_not_called()


@pytest.mark.parametrize("informar_false", [True, False])
def test_sem_exigencia_preserva_consulta_e_aviso(informar_false):
    payload = pedido()
    if informar_false:
        payload["evitar_escadas"] = False
    else:
        del payload["evitar_escadas"]
    rota = {"tipo": "rota_real", "trajeto": [[-23.55, -46.63], [-23.56, -46.64]]}
    with patch("backend.src.transitous_api.consultar_transitous", return_value=rota):
        resposta = client.post("/rotas/reais", json=payload)

    assert resposta.status_code == 200
    assert resposta.json()["trajeto"] == rota["trajeto"]
    assert resposta.json()["acessibilidade"]["status"] == "NAO_VERIFICADA"
    assert resposta.json()["acessibilidade"]["solicitou_sem_degraus"] is False


def test_cliente_nao_pode_autodeclarar_rota_confirmada():
    payload = pedido()
    payload["acessibilidade"] = {"status": "COMPATIVEL"}
    payload["permitir_simulada"] = True
    with patch("backend.src.transitous_api.consultar_transitous") as provedor:
        resposta = client.post("/rotas/reais", json=payload)
    assert resposta.status_code == 409
    provedor.assert_not_called()


@pytest.mark.parametrize("modal", ["ape", "onibus", "ferroviario", "todos"])
def test_chat_preserva_exigencia_sem_sugerir_remove_la(modal):
    payload = pedido(modal)
    payload["pergunta"] = "Como chegar ao meu destino?"
    with patch("backend.src.transitous_api.consultar_transitous") as provedor:
        resposta = client.post("/agente/conversar", json=payload)

    assert resposta.status_code == 200
    dados = resposta.json()
    assert dados["origem_resposta"] == "acessibilidade_nao_confirmada"
    assert dados["rota"] is None
    assert dados["fontes"] == []
    assert dados["sugestoes"] == []
    assert "Nenhuma rota foi recomendada" in dados["resposta"]
    provedor.assert_not_called()


@pytest.mark.parametrize("pergunta", ["Como chegar sem escadas?", "Como chegar sem degraus?"])
def test_chat_exigencia_expressa_no_texto(pergunta):
    payload = pedido("todos")
    payload["evitar_escadas"] = False
    payload["pergunta"] = pergunta
    with patch("backend.src.transitous_api.consultar_transitous") as provedor:
        r = client.post("/agente/conversar", json=payload)
    assert r.status_code == 200
    assert r.json()["origem_resposta"] == "acessibilidade_nao_confirmada"
    assert r.json()["rota"] is None
    provedor.assert_not_called()
