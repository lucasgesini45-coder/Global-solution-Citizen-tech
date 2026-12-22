import pytest

from backend.src.transitous_api import MARGEM_FOLGA_SEGUNDOS, detalhes_temporais


def _etapas(intervalo_seg: int, duracao_walk, incluir_walk: bool = True):
    # desembarque em 09:10:00, embarque seguinte após intervalo_seg
    hora_emb = 10 + intervalo_seg // 60
    min_emb = hora_emb % 60
    hora_real = 9 + hora_emb // 60
    etapas = [
        {
            "modal": "BUS",
            "linha": "175T-10",
            "para": "Parada A",
            "embarque": "2026-12-07T09:00:00-03:00",
            "desembarque": "2026-12-07T09:10:00-03:00",
            "duracao_segundos": 600,
        }
    ]
    if incluir_walk:
        etapas.append({"modal": "WALK", "duracao_segundos": duracao_walk})
    etapas.append(
        {
            "modal": "RAIL",
            "linha": "CPTM L09",
            "de": "Estação B",
            "embarque": f"2026-12-07T{hora_real:02d}:{min_emb:02d}:{intervalo_seg % 60:02d}-03:00",
            "desembarque": "2026-12-07T09:40:00-03:00",
            "duracao_segundos": 1200,
        }
    )
    return etapas


def test_situacao_compativel_e_limite_120():
    assert MARGEM_FOLGA_SEGUNDOS == 120
    t = detalhes_temporais(_etapas(300, 180))["transferencias"][0]
    assert t["caminhada_segundos"] == 180
    assert t["margem_segundos"] == 120
    assert t["situacao"] == "compativel"


def test_situacao_apertada_e_limite_0():
    t_zero = detalhes_temporais(_etapas(180, 180))["transferencias"][0]
    assert t_zero["margem_segundos"] == 0
    assert t_zero["situacao"] == "apertada"

    t_119 = detalhes_temporais(_etapas(299, 180))["transferencias"][0]
    assert t_119["margem_segundos"] == 119
    assert t_119["situacao"] == "apertada"


def test_situacao_incompativel():
    t = detalhes_temporais(_etapas(120, 180))["transferencias"][0]
    assert t["caminhada_segundos"] == 180
    assert t["margem_segundos"] == -60
    assert t["situacao"] == "incompativel"


def test_situacao_nao_verificada_por_caminhada_ou_intervalo():
    t_walk_none = detalhes_temporais(_etapas(300, None))["transferencias"][0]
    assert t_walk_none["caminhada_segundos"] is None
    assert t_walk_none["margem_segundos"] is None
    assert t_walk_none["situacao"] == "nao_verificada"

    etapas_sem_horario = _etapas(300, 120)
    etapas_sem_horario[2]["embarque"] = None
    t_sem_horario = detalhes_temporais(etapas_sem_horario)["transferencias"][0]
    assert t_sem_horario["intervalo_segundos"] is None
    assert t_sem_horario["caminhada_segundos"] == 120
    assert t_sem_horario["margem_segundos"] is None
    assert t_sem_horario["situacao"] == "nao_verificada"


def test_sem_etapa_walk_caminhada_zero():
    t = detalhes_temporais(_etapas(120, None, incluir_walk=False))["transferencias"][0]
    assert t["caminhada_segundos"] == 0
    assert t["margem_segundos"] == 120
    assert t["situacao"] == "compativel"
