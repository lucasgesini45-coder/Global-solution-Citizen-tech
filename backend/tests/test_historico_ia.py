from unittest.mock import patch, MagicMock
from uuid import uuid4
import os

import pytest
from fastapi.testclient import TestClient
from backend.src.api import app
from backend.src import historico_ia as h

client = TestClient(app)
RESULTADO = {"resposta": "Consulte a fonte oficial.", "origem_resposta": "documento_oficial", "tema_contexto": "cartoes"}


@pytest.fixture
def habilitado(monkeypatch):
    monkeypatch.setenv("CHAT_HISTORY_DATABASE_URL", "postgresql://teste")
    monkeypatch.setenv("CHAT_HISTORY_ENABLED", "true")


def test_sem_consentimento_nunca_conecta(habilitado):
    with patch.object(h, "conectar") as conectar:
        assert h.registrar("Oi", RESULTADO, False, uuid4()) == {"status": "desativado"}
        r = client.post("/agente/conversar", json={"pergunta":"Oi"})
        assert r.json()["historico"]["status"] == "desativado"
        conectar.assert_not_called()


def test_sem_banco_e_sem_ativacao_nao_interrompe_chat(monkeypatch):
    monkeypatch.delenv("CHAT_HISTORY_DATABASE_URL", raising=False)
    monkeypatch.delenv("CHAT_HISTORY_ENABLED", raising=False)
    r = client.post("/agente/conversar", json={"pergunta":"Oi", "consentimento_historico":True, "sessao_historico":str(uuid4())})
    assert r.status_code == 200
    assert r.json()["historico"]["status"] == "indisponivel"
    assert "Olá" in r.json()["resposta"]
    assert not client.get("/agente/historico/status").json()["disponivel"]
    assert client.post("/agente/historico/sessao").status_code == 503


def test_coleta_com_consentimento_e_token_hash(habilitado):
    conexao = MagicMock()
    cursor = conexao.__enter__.return_value.cursor.return_value.__enter__.return_value
    sessao = uuid4()
    with patch.object(h, "conectar", return_value=conexao):
        r = h.registrar("Como emitir cartão?", RESULTADO, True, sessao)
    assert r == {"status":"salvo", "texto_omitido":False}
    sql, parametros = cursor.execute.call_args.args
    assert "INSERT INTO" in sql
    assert parametros[1] == h.chave_sessao(sessao) and parametros[1] != str(sessao)
    assert parametros[2] == "Como emitir cartão?"


def test_texto_livre_e_rotas_nao_salvos():
    for pergunta in ["Meu nome é Ana", "Meu CPF é 123.456.789-00", "Qual tarifa?", "Sou cadeirante", "Como chegar ao destino?"]:
        dados = h.dados_interacao(pergunta, RESULTADO)
        assert dados[:2] == (None, None) and dados[-1]
    assert h.dados_interacao("Como emitir cartão?", {**RESULTADO,"rota": {"trajeto":[[1,2]]}})[:2] == (None,None)
    assert h.dados_interacao("Como emitir cartão?", RESULTADO, "cartao_comum")[:2] == (None,None)
    assert h.dados_interacao("Como emitir cartão?", {**RESULTADO,"tema_contexto":"gratuidade_pcd"})[:3] == (None,None,None)


def test_banco_falha_sem_interromper_chat(habilitado):
    with patch.object(h,"conectar",side_effect=RuntimeError):
        r=client.post("/agente/conversar",json={"pergunta":"Oi","consentimento_historico":True,"sessao_historico":str(uuid4())})
    assert r.status_code==200 and r.json()["historico"]["status"]=="indisponivel"


def test_sem_sessao_nao_cria_registro(habilitado):
    with patch.object(h,"conectar") as con:
        assert h.registrar("Oi",RESULTADO,True)=={"status":"indisponivel"}
        con.assert_not_called()
    r=client.post("/agente/historico/sessao")
    assert r.status_code==200 and r.headers["cache-control"]=="no-store"
    assert r.json()["sessao"]!=client.post("/agente/historico/sessao").json()["sessao"]


def test_admin_bloqueado_sem_token(habilitado,monkeypatch):
    monkeypatch.setenv("CHAT_HISTORY_ADMIN_TOKEN","a"*40)
    assert client.get("/agente/historico/admin").status_code==401
    assert client.get("/agente/historico/admin",headers={"Authorization":"Bearer errado"}).status_code==401


def test_exclusao_apos_desativar_coleta(habilitado,monkeypatch):
    monkeypatch.setenv("CHAT_HISTORY_ENABLED","false")
    conexao=MagicMock()
    cursor=conexao.__enter__.return_value.cursor.return_value.__enter__.return_value
    sessao=uuid4()
    with patch.object(h,"conectar",return_value=conexao):
        r=client.post("/agente/historico/apagar",json={"sessao":str(sessao)})
    assert r.json()["status"]=="apagado"
    assert r.headers["cache-control"]=="no-store"
    sql,parametros=cursor.execute.call_args.args
    assert "WHERE sessao_hash = %s" in sql and parametros==(h.chave_sessao(sessao),)


@pytest.mark.skipif(not os.getenv("CITIZEN_TEST_POSTGRES_URL"),reason="PostgreSQL isolado somente na CI de integração")
def test_postgres_real_isolamento_retencao_e_exclusao(monkeypatch):
    url=os.environ["CITIZEN_TEST_POSTGRES_URL"]
    monkeypatch.setenv("CHAT_HISTORY_DATABASE_URL",url)
    monkeypatch.setenv("CHAT_HISTORY_ENABLED","true")
    monkeypatch.setenv("CHAT_HISTORY_ADMIN_TOKEN","a"*40)
    a,b=uuid4(),uuid4()
    assert h.registrar("Como emitir cartão?",RESULTADO,True,a)["status"]=="salvo"
    assert h.registrar("Meu nome é Ana",RESULTADO,True,b)["texto_omitido"]
    def ler(sessao):
        r=client.post("/agente/historico/consultar",json={"sessao":str(sessao)})
        assert r.status_code==200
        assert r.headers["cache-control"]=="no-store"
        return r.json()["interacoes"]
    try:
        assert len(ler(a))==1 and ler(a)[0]["pergunta"]=="Como emitir cartão?"
        assert len(ler(b))==1 and ler(b)[0]["pergunta"] is None
        assert ler(uuid4())==[]
        r=client.get("/agente/historico/admin",headers={"Authorization":"Bearer "+"a"*40})
        assert r.status_code==200 and r.json()["resumo"]["total"]>=2
        assert r.headers["cache-control"]=="no-store"
        assert "interacoes" not in r.json()
        with h.conectar() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE citizen_ia_historico_v2 SET criado_em=NOW() - INTERVAL '29 days' "
                    "WHERE sessao_hash=%s",
                    (h.chave_sessao(a),),
                )
                cur.execute("UPDATE citizen_ia_historico_v2 SET criado_em=NOW()-INTERVAL '31 days' WHERE sessao_hash=%s",(h.chave_sessao(b),))
        assert h.limpar_expirados() >= 1
        assert ler(b)==[]
        preservadas = ler(a)
        assert len(preservadas) == 1
        assert preservadas[0]["pergunta"] == "Como emitir cartão?"
        assert client.post("/agente/historico/apagar",json={"sessao":str(a)}).json()["status"]=="apagado"
        assert ler(a)==[]
    finally:
        for sessao in (a,b):
            client.post("/agente/historico/apagar",json={"sessao":str(sessao)})


def test_limpeza_sem_configuracao_falha_sem_conectar(monkeypatch, capsys):
    monkeypatch.delenv("CHAT_HISTORY_DATABASE_URL", raising=False)
    with patch.object(h, "conectar") as conectar:
        assert h.executar_limpeza() == 1
        conectar.assert_not_called()
    assert "ERRO" in capsys.readouterr().out


def test_limpeza_falha_sem_expor_excecao(habilitado, capsys):
    with patch.object(h, "conectar", side_effect=RuntimeError("SEGREDO_DO_DRIVER")):
        assert h.executar_limpeza() == 1
    saida = capsys.readouterr().out
    assert "ERRO" in saida and "SEGREDO_DO_DRIVER" not in saida


def test_limpeza_sucesso_e_contagem(habilitado, capsys):
    conexao = MagicMock()
    cursor = conexao.__enter__.return_value.cursor.return_value.__enter__.return_value
    cursor.rowcount = 3
    with patch.object(h, "conectar", return_value=conexao):
        assert h.executar_limpeza() == 0
    assert "registros removidos=3" in capsys.readouterr().out
    assert "DELETE FROM citizen_ia_historico_v2" in cursor.execute.call_args.args[0]
