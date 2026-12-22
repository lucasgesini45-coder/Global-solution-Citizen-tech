from datetime import date, datetime
import json
from unittest.mock import patch
import pytest

from backend.src.rotas.catalogo_tarifario import carregar_catalogo, validar_catalogo, vigencia_em
from backend.src.rotas.tarifas_reais import calcular_tarifa_real


def test_dia_dentro_da_vigencia():
    v = vigencia_em(date(2026, 12, 10), hoje=date(2026, 12, 10))
    assert v is not None
    assert v["inicio"] == date(2026, 1, 6)
    assert v["revisar_ate"] == date(2026, 12, 31)
    assert v["valores"]["comum"]["onibus"] == 530


def test_dia_depois_de_revisar_ate():
    assert vigencia_em(date(2027, 1, 1), hoje=date(2026, 12, 10)) is None
    assert vigencia_em(date(2026, 12, 10), hoje=date(2027, 1, 1)) is None


def test_duas_vigencias_troca_na_data_de_inicio():
    dados_ficticios = {
        "vigencias": [
            {
                "inicio": "2026-01-01",
                "verificado_em": "2026-01-01",
                "revisar_ate": "2027-12-31",
                "fonte": "https://exemplo.test/2026",
                "valores": {
                    "comum": {"onibus": 500, "trilhos": 500, "integrada": 800},
                    "vale_transporte": {"onibus": 550, "trilhos": 550, "integrada": 900},
                    "estudante": {"onibus": 250, "trilhos": 250, "integrada": 400},
                },
                "domingo_gratuito": True,
                "feriados_gratuitos": ["01-01"],
            },
            {
                "inicio": "2027-01-01",
                "verificado_em": "2026-12-20",
                "revisar_ate": "2027-12-31",
                "fonte": "https://exemplo.test/2027",
                "valores": {
                    "comum": {"onibus": 600, "trilhos": 600, "integrada": 950},
                    "vale_transporte": {"onibus": 650, "trilhos": 650, "integrada": 1100},
                    "estudante": {"onibus": 300, "trilhos": 300, "integrada": 475},
                },
                "domingo_gratuito": True,
                "feriados_gratuitos": ["01-01"],
            },
        ]
    }
    vigencias = validar_catalogo(dados_ficticios)
    antes = vigencia_em(date(2026, 12, 31), hoje=date(2026, 12, 20), vigencias=vigencias)
    na_data = vigencia_em(date(2027, 1, 1), hoje=date(2026, 12, 20), vigencias=vigencias)
    assert antes is not None and antes["valores"]["comum"]["onibus"] == 500
    assert na_data is not None and na_data["valores"]["comum"]["onibus"] == 600


def test_arquivo_com_campo_ausente(tmp_path):
    arquivo = tmp_path / "catalogo_invalido.json"
    arquivo.write_text(
        json.dumps({"vigencias": [{"inicio": "2026-01-06"}]}),
        encoding="utf-8",
    )
    carregar_catalogo.cache_clear()
    with pytest.raises(ValueError):
        carregar_catalogo(arquivo)


def test_valido_ate_na_resposta_de_tarifa():
    etapa_bus = {
        "modal": "BUS",
        "operador": "SPTrans",
        "linha": "175T-10",
        "embarque": "2026-12-07T08:00:00-03:00",
    }
    with patch("backend.src.rotas.tarifas_reais.datetime", wraps=datetime) as m:
        m.now.return_value = datetime.fromisoformat("2026-12-07T08:00:00-03:00")
        confirmada = calcular_tarifa_real([etapa_bus], "bilhete_unico")
        caminhada = calcular_tarifa_real([{"modal": "WALK"}])
        indisponivel = calcular_tarifa_real([etapa_bus])
    assert confirmada["status"] == "confirmada"
    assert confirmada["valido_ate"] == "2026-12-31"
    assert caminhada["status"] == "confirmada"
    assert caminhada["valido_ate"] is None
    assert indisponivel["status"] == "indisponivel"
    assert indisponivel["valido_ate"] is None
