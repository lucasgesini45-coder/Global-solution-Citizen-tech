"""Diagnóstico do GTFS local; não representa cobertura do roteador externo."""
from datetime import date, datetime
from pathlib import Path
import sqlite3
from zoneinfo import ZoneInfo

from backend.src.config_app import obter_caminho_banco

SISTEMAS = ("sptrans", "metroferroviario", "emtu")
SP = ZoneInfo("America/Sao_Paulo")
MAX_IDADE_DIAS = 30


def _data(valor):
    try:
        return date.fromisoformat(valor)
    except (TypeError, ValueError):
        return None


def _diagnosticar(con, feed, dia, hoje, max_idade):
    f = dict(feed)
    fid = f["id"]
    inicio, fim = _data(f["validade_inicio"]), _data(f["validade_fim"])
    try:
        importado = datetime.fromisoformat(f["importado_em"])
        idade = (hoje - (importado.astimezone(SP).date() if importado.tzinfo else importado.date())).days
    except (TypeError, ValueError):
        idade = None
    # Identificador SQL derivado exclusivamente do weekday (0..6).
    coluna = f"dia{dia.weekday()}"
    linhas = con.execute(f"""
        SELECT l.operador, l.modal, COUNT(DISTINCT l.id) AS linhas,
               COUNT(v.id) AS viagens_programadas
        FROM viagens v JOIN servicos s
          ON s.feed_id=v.feed_id AND s.id=v.servico_id
        JOIN padroes p ON p.feed_id=v.feed_id AND p.id=v.padrao_id
        JOIN linhas l ON l.feed_id=p.feed_id AND l.id=p.linha_id
        LEFT JOIN servicos_excecoes e
          ON e.feed_id=s.feed_id AND e.servico_id=s.id AND e.data=?
        WHERE v.feed_id=? AND (e.tipo=1 OR
          (e.tipo IS NULL AND s.inicio<=? AND s.fim>=? AND s.{coluna}=1))
        GROUP BY l.operador,l.modal ORDER BY l.operador,l.modal
    """, (dia.isoformat(), fid, dia.isoformat(), dia.isoformat())).fetchall()
    inventario = {t: con.execute(f"SELECT COUNT(*) FROM {t} WHERE feed_id=?", (fid,)).fetchone()[0]
                  for t in ("paradas", "linhas", "padroes", "viagens")}
    divergencias = [t for t,n in inventario.items() if n != f["n_"+t]]
    operadores = [dict(r) for r in con.execute(
        "SELECT operador,modal,COUNT(*) AS linhas FROM linhas WHERE feed_id=? GROUP BY operador,modal ORDER BY operador,modal", (fid,))]
    total = sum(r["viagens_programadas"] for r in linhas)
    motivos = []
    if f["origem_dados"] != "real":
        status = "indisponivel"
        motivos.append("Feed de teste ou histórico não comprova cobertura real.")
    elif inicio and fim and inicio > fim:
        status = "parcial"
        motivos.append("Intervalo de vigência inconsistente.")
    elif fim and (hoje > fim or dia > fim):
        status = "desatualizada"
        motivos.append("Feed expirado na data atual ou consultada.")
    elif inicio and dia < inicio:
        status = "indisponivel"
        motivos.append("Feed ainda não vigente para a data consultada.")
    elif idade is not None and idade > max_idade:
        status = "desatualizada"
        motivos.append("Importação ultrapassou a política local de revisão.")
    elif not inicio or not fim or idade is None or idade < 0 or not all(inventario.values()) or divergencias:
        status = "parcial"
        motivos.append("Metadados ou inventário incompletos ou inconsistentes.")
    elif not total:
        status = "indisponivel"
        motivos.append("Nenhuma viagem programada para o dia de serviço consultado.")
    else:
        status = "disponivel"
        motivos.append("Feed local vigente, com viagens programadas; operação real não verificada.")
    return {"sistema":f["sistema"], "status":status, "origem_dados":f["origem_dados"],
            "fonte_url":f["fonte_url"], "versao":f["versao"], "sha256":f["arquivo_sha256"],
            "validade_inicio":f["validade_inicio"], "validade_fim":f["validade_fim"],
            "importado_em":f["importado_em"], "idade_importacao_dias":idade,
            "inventario":inventario, "divergencias_inventario":divergencias,
            "operadores":operadores, "servicos_do_dia":[dict(r) for r in linhas],
            "viagens_programadas":total, "motivos":motivos,
            "municipios":None, "tarifas_gtfs":None, "ultima_atualizacao_fonte":None}


def consultar_cobertura(caminho=None, dia=None, hoje=None, max_idade=MAX_IDADE_DIAS):
    hoje = hoje or datetime.now(SP).date()
    dia = dia or hoje
    caminho = Path(caminho or obter_caminho_banco()).resolve()
    feeds = {}
    erro = None
    # Endpoint de leitura: não cria nem migra banco, nem importa fixtures.
    if caminho.is_file():
        try:
            con = sqlite3.connect(caminho.as_uri()+"?mode=ro", uri=True, timeout=5)
            try:
                con.row_factory = sqlite3.Row
                con.execute("BEGIN")
                for f in con.execute("SELECT * FROM feeds WHERE ativo=1").fetchall():
                    feeds[f["sistema"]] = _diagnosticar(con,f,dia,hoje,max_idade)
            finally:
                con.close()
        except sqlite3.Error:
            feeds = {}
            erro = "Banco GTFS local indisponível ou não inicializado."
    else:
        erro = "Banco GTFS local não encontrado."
    sistemas = [feeds.get(s, {"sistema":s,"status":"indisponivel",
                "motivos":[erro or "Nenhum feed ativo importado."]}) for s in SISTEMAS]
    estados = [s["status"] for s in sistemas]
    status = ("disponivel" if all(s=="disponivel" for s in estados) else
              "desatualizada" if all(s=="desatualizada" for s in estados) else
              "indisponivel" if all(s=="indisponivel" for s in estados) else "parcial")
    return {"escopo":"gtfs_local", "status":status, "data_servico":dia.isoformat(),
            "data_verificacao":hoje.isoformat(), "limite_idade_importacao_dias":max_idade,
            "sistemas":sistemas, "transitous":{"status":"nao_verificado",
            "fonte":"https://transitous.org/sources/",
            "aviso":"O GTFS local não comprova a cobertura nem a atualização do Transitous."},
            "aviso":"Disponibilidade de dados programados não garante operação, cobertura geográfica integral ou atualização na origem."}
