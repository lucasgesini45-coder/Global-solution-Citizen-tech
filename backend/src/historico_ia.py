"""Histórico opcional do agente. Capacidade de sessão aleatória, sem conta.
Texto livre nunca é persistido; somente perguntas públicas exatas elegíveis.
"""
from __future__ import annotations

import hashlib
import hmac
import os
from uuid import UUID, uuid4

from fastapi import APIRouter, Header, HTTPException, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel

router = APIRouter(prefix="/agente/historico", tags=["Histórico IA"])
RETENCAO_DIAS = 30
AVISO_PRIVACIDADE = ("Sem consentimento, o agente não guarda as perguntas. Com histórico disponível e autorizado, "
                     "registra interações por até 30 dias; só perguntas públicas predefinidas podem ter texto salvo. "
                     "Você pode excluir a sessão.")
ORIGENS = {"base_verificada", "documento_oficial", "motor_rotas", "orientacao_do_app",
           "classificador_academico", "rota_indisponivel", "ambiguo", "fora_escopo",
           "indisponivel", "sem_resposta_verificada", "acessibilidade_nao_confirmada"}
POSITIVOS = {"base_verificada", "documento_oficial", "motor_rotas", "orientacao_do_app", "classificador_academico"}
CATEGORIAS = {"rota", "gratuidade", "gratuidade_pcd", "cartoes", "cartao_comum",
              "acessibilidade", "tarifas", "direitos", "servicos", "integracao", "privacidade"}
PERGUNTAS_PUBLICAS = {"Como emitir cartão?", "Quem tem direito à gratuidade?",
                     "Quais são meus direitos?", "Como funciona a integração?",
                     "Como funciona o planejamento econômico?"}


def database_url():
    return os.environ.get("CHAT_HISTORY_DATABASE_URL", "").strip()


def disponivel():
    return bool(database_url()) and os.environ.get("CHAT_HISTORY_ENABLED", "").strip().lower() == "true"


def conectar():
    import psycopg
    return psycopg.connect(database_url(), connect_timeout=4,
                           options="-c statement_timeout=4000 -c lock_timeout=2000")


def chave_sessao(sessao: UUID):
    return hashlib.sha256(sessao.bytes).hexdigest()


def preparar(cur):
    # Tabela nova: não migra ou expõe registros de uma instalação anterior.
    cur.execute("""
        CREATE TABLE IF NOT EXISTS citizen_ia_historico_v2 (
            id UUID PRIMARY KEY,
            sessao_hash CHAR(64) NOT NULL,
            pergunta TEXT,
            resposta TEXT,
            categoria VARCHAR(40),
            origem_resposta VARCHAR(50) NOT NULL,
            respondida BOOLEAN NOT NULL,
            texto_omitido BOOLEAN NOT NULL,
            criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS citizen_ia_hist_v2_data ON citizen_ia_historico_v2(criado_em)")
    cur.execute("CREATE INDEX IF NOT EXISTS citizen_ia_hist_v2_sessao ON citizen_ia_historico_v2(sessao_hash)")


def purgar(cur):
    cur.execute("DELETE FROM citizen_ia_historico_v2 WHERE criado_em <= NOW() - INTERVAL '30 days'")


def dados_interacao(pergunta, resultado, contexto=None):
    origem = resultado.get("origem_resposta")
    origem = origem if isinstance(origem, str) and origem in ORIGENS else "desconhecida"
    categoria = resultado.get("tema_contexto")
    # Não gravar categoria sensível de saúde/deficiência.
    categoria = categoria if isinstance(categoria, str) and categoria in CATEGORIAS - {"gratuidade_pcd", "acessibilidade"} else None
    publico = (pergunta in PERGUNTAS_PUBLICAS and contexto is None and not resultado.get("rota")
               and origem in {"base_verificada", "documento_oficial", "orientacao_do_app"}
               and categoria not in {"rota"} and resultado.get("tema_contexto") not in {"gratuidade_pcd", "acessibilidade"})
    # Somente uma pergunta fixa pública; a resposta vem do motor local de orientações.
    resposta = resultado.get("resposta")
    publico = publico and isinstance(resposta, str)
    return (pergunta if publico else None, resposta[:8000] if publico else None,
            categoria, origem, origem in POSITIVOS, not publico)


def registrar(pergunta, resultado, consentimento=False, sessao=None, *, contexto=None):
    if not consentimento:
        return {"status": "desativado"}
    if not disponivel() or sessao is None:
        return {"status": "indisponivel"}
    dados = dados_interacao(pergunta, resultado, contexto)
    try:
        with conectar() as conn:
            with conn.cursor() as cur:
                preparar(cur)
                purgar(cur)
                cur.execute("""
                    INSERT INTO citizen_ia_historico_v2
                    (id, sessao_hash, pergunta, resposta, categoria, origem_resposta, respondida, texto_omitido)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
                """, (uuid4(), chave_sessao(sessao), *dados))
        return {"status": "salvo", "texto_omitido": dados[-1]}
    except Exception:
        # Não registrar texto, credenciais, token ou exceção detalhada.
        return {"status": "indisponivel"}


class SessaoEntrada(BaseModel):
    sessao: UUID


@router.get("/status")
def status():
    return {"disponivel": disponivel(), "retencao_dias": RETENCAO_DIAS}


@router.post("/sessao")
def criar_sessao():
    if not disponivel():
        raise HTTPException(503, "Histórico indisponível.")
    return JSONResponse({"sessao": str(uuid4())}, headers={"Cache-Control": "no-store"})


@router.post("/apagar")
def apagar(entrada: SessaoEntrada, response: Response):
    response.headers["Cache-Control"] = "no-store"
    # Exclusão continua disponível mesmo com novas gravações desativadas.
    if not database_url():
        raise HTTPException(503, "Histórico indisponível.")
    try:
        with conectar() as conn:
            with conn.cursor() as cur:
                preparar(cur)
                cur.execute("DELETE FROM citizen_ia_historico_v2 WHERE sessao_hash = %s", (chave_sessao(entrada.sessao),))
        return {"status": "apagado"}
    except Exception:
        raise HTTPException(503, "Não foi possível excluir o histórico.") from None


@router.post("/consultar")
def consultar(entrada: SessaoEntrada, response: Response):
    response.headers["Cache-Control"] = "no-store"
    if not database_url():
        raise HTTPException(503, "Histórico indisponível.")
    try:
        from psycopg.rows import dict_row
        with conectar() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                preparar(cur)
                purgar(cur)
                cur.execute("""SELECT pergunta, resposta, categoria, origem_resposta, texto_omitido, criado_em
                    FROM citizen_ia_historico_v2 WHERE sessao_hash = %s
                    ORDER BY criado_em DESC, id DESC LIMIT 100""", (chave_sessao(entrada.sessao),))
                return {"interacoes": cur.fetchall(), "retencao_dias": RETENCAO_DIAS}
    except Exception:
        raise HTTPException(503, "Não foi possível consultar o histórico.") from None


def autorizar(authorization):
    token = os.environ.get("CHAT_HISTORY_ADMIN_TOKEN", "").strip()
    if len(token) < 32 or not authorization or not hmac.compare_digest(authorization.encode(), ("Bearer " + token).encode()):
        raise HTTPException(401, "Acesso não autorizado.")
    if not database_url():
        raise HTTPException(503, "Histórico indisponível.")


@router.get("/admin")
def consultar_admin(response: Response, authorization: str | None = Header(default=None)):
    response.headers["Cache-Control"] = "no-store"
    autorizar(authorization)
    try:
        from psycopg.rows import dict_row
        with conectar() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                preparar(cur)
                purgar(cur)
                cur.execute("""SELECT count(*) AS total, count(*) FILTER (WHERE respondida) AS respondidas,
                    count(*) FILTER (WHERE texto_omitido) AS textos_omitidos FROM citizen_ia_historico_v2""")
                resumo = cur.fetchone()
                cur.execute("""SELECT coalesce(categoria, 'sem_categoria') AS categoria, count(*) AS total
                    FROM citizen_ia_historico_v2 GROUP BY 1 ORDER BY 2 DESC, 1""")
                return {"resumo": resumo, "categorias": cur.fetchall(), "retencao_dias": RETENCAO_DIAS}
    except Exception:
        raise HTTPException(503, "Não foi possível consultar o histórico.") from None


def limpar_expirados():
    # Job de retenção não pode declarar sucesso sem conexão configurada.
    if not database_url():
        raise RuntimeError("Conexão do histórico não configurada.")
    with conectar() as conn:
        with conn.cursor() as cur:
            preparar(cur)
            purgar(cur)
            removidos = cur.rowcount
    return removidos


def executar_limpeza():
    try:
        removidos = limpar_expirados()
    except Exception:
        # Não propagar exceções do driver, que podem conter dados de conexão.
        print("ERRO: limpeza do histórico não concluída.", flush=True)
        return 1
    print(f"OK: limpeza do histórico concluída; registros removidos={removidos}.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(executar_limpeza())
