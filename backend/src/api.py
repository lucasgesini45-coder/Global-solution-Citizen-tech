# encoding: utf-8
"""API única para site e celular."""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from pydantic import BaseModel, Field

from .core import carregar, responder, GRAFO
from .rotas_api import router as rotas_router
from .enderecos_api import router as enderecos_router
from .assistente.rotas_api import roteador as roteador_assistente
from .acessibilidade_api import router as router_acessibilidade
from .agente_api import router as router_agente
from .historico_ia import router as router_historico

from .transporte.cobertura_api import router as cobertura_router
from .horarios_api import router as router_horarios

app = FastAPI(title="Citizen Mobilidade", version="0.1.0")
app.add_middleware(GZipMiddleware, minimum_size=1024)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8081", "http://127.0.0.1:8081", "http://localhost:19006"],
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1):[0-9]+$",
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.include_router(cobertura_router)
app.include_router(router_horarios)
app.include_router(rotas_router)
app.include_router(enderecos_router)
app.include_router(roteador_assistente)
app.include_router(router_acessibilidade)
app.include_router(router_agente)
app.include_router(router_historico)


class Pergunta(BaseModel):
    pergunta: str = Field(max_length=500)
    modelo: str = "B"


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/temas")
def temas():
    return GRAFO


@app.post("/consultar")
def consultar(body: Pergunta):
    try:
        return responder(body.pergunta, carregar(), body.modelo)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc