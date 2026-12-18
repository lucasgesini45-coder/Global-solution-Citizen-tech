"""Contratos locais do Expo e persistência entre inicializações."""
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from backend.src.db.conexao import iniciar_banco


@pytest.mark.parametrize("origem", ["http://localhost:8081", "http://127.0.0.1:8081"])
def test_expo_pode_enviar_json_e_consultar_status(origem):
    from backend.src.api import app

    with TestClient(app) as cliente:
        resposta = cliente.options("/rotas/reais", headers={
            "Origin": origem,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        })
        assert resposta.status_code == 200
        assert resposta.headers["access-control-allow-origin"] == origem
        status = cliente.get("/agente/historico/status", headers={"Origin": origem})
        assert status.status_code == 200
        assert status.headers["access-control-allow-origin"] == origem
        assert isinstance(status.json()["disponivel"], bool)


def test_reinicializar_sqlite_preserva_usuario(tmp_path):
    arquivo = tmp_path / "teste.sqlite"
    with closing(iniciar_banco(arquivo)) as banco:
        banco.execute(
            "INSERT INTO usuarios (id, token_hash, criado_em, ultimo_acesso_em) "
            "VALUES (?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)",
            ("teste", "hash-ficticio"),
        )
        banco.commit()

    with closing(iniciar_banco(arquivo)) as banco:
        assert banco.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        usuario = banco.execute("SELECT token_hash FROM usuarios WHERE id = ?", ("teste",)).fetchone()
        assert usuario is not None
        assert usuario["token_hash"] == "hash-ficticio"

@pytest.mark.parametrize("separador", ["/", "\\"])
def test_cobertura_reconhece_caminhos_linux_e_windows(separador):
    from backend.tests.verificar_cobertura import MODULOS, verificar

    arquivos = {
        nome.replace("/", separador): {"summary": {"num_statements": 100, "covered_lines": 85}}
        for nome in MODULOS
    }
    assert verificar({"files": arquivos}) == []
    arquivos[MODULOS[0].replace("/", separador)]["summary"]["covered_lines"] = 84
    assert verificar({"files": arquivos}) == [MODULOS[0]]
