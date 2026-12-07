from datetime import date
import pytest
from backend.src.transporte.cobertura import consultar_cobertura
from backend.src.transporte.validacao import parse_hhmmss_para_segundos
from backend.src.db.conexao import iniciar_banco
from backend.src.api import app

HOJE=date(2026,12,7)

@pytest.fixture
def banco(tmp_path):
    p=tmp_path/"gtfs.db"
    c=iniciar_banco(p)
    with c:
        c.execute("""INSERT INTO feeds(id,sistema,fonte_url,arquivo_nome,arquivo_sha256,versao,
          validade_inicio,validade_fim,origem_dados,importado_em,ativo,n_paradas,n_linhas,n_padroes,n_viagens)
          VALUES(1,'sptrans','https://example.invalid','fixture.zip','fixture','v1',
          '2026-01-01','2026-12-31','real','2026-12-01T12:00:00',1,1,1,1,1)""")
        c.execute("INSERT INTO paradas VALUES(1,'P','P',-23.5,-46.6,0,0)")
        c.execute("INSERT INTO linhas VALUES(1,'L','L',NULL,'Operador fixture','onibus')")
        c.execute("INSERT INTO servicos VALUES(1,'S',1,0,0,0,0,0,0,'2026-01-01','2026-12-31')")
        c.execute("INSERT INTO padroes VALUES(1,1,'L','0',2,600)")
        c.execute("INSERT INTO viagens VALUES(1,'V',1,'S',28800)")
    c.close()
    return p

def status(banco,dia=HOJE):
    return consultar_cobertura(banco,dia=dia,hoje=HOJE)["sistemas"][0]

def alterar(banco,sql):
    c=iniciar_banco(banco)
    with c:
        c.execute(sql)
    c.close()

def test_banco_ausente_nao_cria(tmp_path):
    p=tmp_path/"ausente.db"
    r=consultar_cobertura(p,hoje=HOJE)
    assert r["status"]=="indisponivel"
    assert not p.exists()
    assert r["transitous"]["status"]=="nao_verificado"

def test_feed_vigente_e_cobertura_parcial(banco):
    r=consultar_cobertura(banco,hoje=HOJE)
    assert r["status"]=="parcial"
    assert status(banco)["status"]=="disponivel"
    assert status(banco)["viagens_programadas"]==1

def test_feed_teste_nao_comprova_cobertura(banco):
    alterar(banco,"UPDATE feeds SET origem_dados='teste'")
    assert status(banco)["status"]=="indisponivel"

def test_feed_expirado(banco):
    alterar(banco,"UPDATE feeds SET validade_fim='2026-12-06'")
    assert status(banco)["status"]=="desatualizada"

def test_importacao_antiga(banco):
    alterar(banco,"UPDATE feeds SET importado_em='2026-10-01'")
    assert status(banco)["status"]=="desatualizada"

def test_calendario_e_excecoes(banco):
    assert status(banco,date(2026,12,8))["status"]=="indisponivel"
    alterar(banco,"INSERT INTO servicos_excecoes VALUES(1,'S','2026-12-08',1)")
    assert status(banco,date(2026,12,8))["viagens_programadas"]==1
    alterar(banco,"INSERT INTO servicos_excecoes VALUES(1,'S','2026-12-07',2)")
    assert status(banco)["viagens_programadas"]==0

def test_inventario_inconsistente(banco):
    alterar(banco,"UPDATE feeds SET n_linhas=2")
    assert status(banco)["status"]=="parcial"

def test_vigencia_desconhecida(banco):
    alterar(banco,"UPDATE feeds SET validade_fim=NULL")
    assert status(banco)["status"]=="parcial"

def test_endpoints_registrados():
    paths=app.openapi()["paths"]
    assert "/api/transport/coverage" in paths
    assert "/api/transport/data-status" in paths

@pytest.mark.parametrize("hora",["-1:00:00","12:60:00","12:00:60"])
def test_horario_invalido(hora):
    with pytest.raises(ValueError):
        parse_hhmmss_para_segundos(hora)

def test_horario_apos_meia_noite():
    assert parse_hhmmss_para_segundos("25:30:00")==91800
