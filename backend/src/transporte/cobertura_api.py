"""Endpoints de diagnóstico de cobertura e atualização GTFS local."""
from datetime import date
from fastapi import APIRouter
from .cobertura import consultar_cobertura

router = APIRouter(tags=["Cobertura GTFS"])

@router.get("/api/transport/coverage")
@router.get("/api/transport/data-status")
def cobertura(data: date | None = None):
    return consultar_cobertura(dia=data)
