from backend.src.transitous_api import _etapas


def test_etapas_preservam_operador_horarios_e_geometria_ausente():
    etapas, status = _etapas({"legs": [{
        "mode": "BUS", "agencyName": "Operador teste", "agencyId": "fixture",
        "startTime": "2026-12-07T08:00:00-03:00",
        "endTime": "2026-12-07T08:15:00-03:00",
        "duration": 900, "realTime": False,
        "from": {"name": "A"}, "to": {"name": "B"}
    }]})
    assert status == "cronologia_consistente"
    assert etapas[0]["operador_id"] == "fixture"
    assert etapas[0]["horario_tipo"] == "programado"
    assert etapas[0]["tempo_min"] == 15
    assert etapas[0]["trajeto"] == []


def test_rejeita_desembarque_anterior_ao_embarque():
    etapas, status = _etapas({"legs": [{
        "startTime": "2026-12-07T08:10:00-03:00",
        "endTime": "2026-12-07T08:00:00-03:00"
    }]})
    assert etapas is None
    assert status == "invalido"


def test_rejeita_baldeacao_sobreposta():
    etapas, status = _etapas({"legs": [
        {"startTime": "2026-12-07T08:00:00-03:00", "endTime": "2026-12-07T08:20:00-03:00"},
        {"startTime": "2026-12-07T08:19:00-03:00", "endTime": "2026-12-07T08:30:00-03:00"}
    ]})
    assert etapas is None
    assert status == "invalido"


def test_ausencia_nao_vira_zero_nem_horario_programado():
    etapas, status = _etapas({"legs": [{"mode": "WALK"}]})
    assert status == "parcial"
    assert etapas[0]["tempo_min"] is None
    assert etapas[0]["embarque"] is None
    assert etapas[0]["horario_tipo"] == "nao_informado"
