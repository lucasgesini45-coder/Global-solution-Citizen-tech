from pathlib import Path
import copy
import json
import re
import pytest

from backend.src.rotas.contratos import (
    ACESS_COMPATIVEL,
    ACESS_INCOMPATIVEL,
    ACESS_NAO_VERIFICADA,
    SEG_SUFICIENTE,
)
from backend.tests.fixtures.rede_demo import criar_rede_demo, ponto
from backend.src.rotas.recomendar import processar_pedido
from backend.src.rotas.tarifas import carregar_regras

O = ponto(0.0, -100.0)
D1 = ponto(4000.0, 300.0)
D3 = ponto(2000.0, 2100.0)
PARTIDA_ISO = "2026-11-09T08:00:00"

PALAVRAS_PROIBIDAS = re.compile(
    r"\b(segura|seguro|garantida|garantido|pontual|sem risco)\b", re.IGNORECASE
)


@pytest.fixture(scope="module")
def rede_demo():
    return criar_rede_demo()


@pytest.fixture(scope="module")
def regras_demo():
    return carregar_regras(str(Path(__file__).resolve().parents[1] / "fixtures" / "tarifas_demo.json"))


def test_t_i01_o_para_d1_sucesso(rede_demo, regras_demo):
    pedido = {
        "origem": {"lat": O[0], "lon": O[1]},
        "destino": {"lat": D1[0], "lon": D1[1]},
        "partida": PARTIDA_ISO,
    }
    resp = processar_pedido(pedido, rede_demo, regras_demo)
    assert resp["erro"] is None
    assert resp["n_rotas"] == 3
    ordens = [r["ordem"] for r in resp["rotas"]]
    assert ordens == [1, 2, 3]

    r1 = resp["rotas"][0]
    assert r1["custo"]["centavos"] == 520
    assert r1["tempo_total_min"] == 24
    assert r1["fontes"][0]["rotulo"] == "planejado"
    assert r1["fontes"][0]["origem_dados"] == "simulado"


def test_t_i02_aviso_seguranca(rede_demo, regras_demo):
    pedido = {
        "origem": {"lat": O[0], "lon": O[1]},
        "destino": {"lat": D1[0], "lon": D1[1]},
        "partida": PARTIDA_ISO,
    }
    resp = processar_pedido(pedido, rede_demo, regras_demo)
    assert "segurança insuficientes" in resp["aviso"]
    for r in resp["rotas"]:
        assert r["seguranca"] == {"status": "indisponivel", "exposicao": None}
    assert resp["criterios_usados"] == ["tempo", "custo"]


def test_t_i03_gancho_exposicao_valido(rede_demo, regras_demo):
    pedido = {
        "origem": {"lat": O[0], "lon": O[1]},
        "destino": {"lat": D1[0], "lon": D1[1]},
        "partida": PARTIDA_ISO,
    }
    avaliar_exp = lambda rota: (0.2, SEG_SUFICIENTE)
    resp = processar_pedido(
        pedido, rede_demo, regras_demo, avaliar_exposicao=avaliar_exp
    )
    assert resp["criterios_usados"] == ["tempo", "custo", "exposicao"]
    assert resp["aviso"] is None


def test_t_i04_gancho_exposicao_invalido(rede_demo, regras_demo):
    pedido = {
        "origem": {"lat": O[0], "lon": O[1]},
        "destino": {"lat": D1[0], "lon": D1[1]},
        "partida": PARTIDA_ISO,
    }
    avaliar_exp = lambda rota: (7.5, SEG_SUFICIENTE)
    resp = processar_pedido(
        pedido, rede_demo, regras_demo, avaliar_exposicao=avaliar_exp
    )
    assert "exposicao" not in resp["criterios_usados"]


def test_t_i05_orcamento_max_510(rede_demo, regras_demo):
    pedido = {
        "origem": {"lat": O[0], "lon": O[1]},
        "destino": {"lat": D1[0], "lon": D1[1]},
        "partida": PARTIDA_ISO,
        "necessidades": {"orcamento_max_centavos": 510},
    }
    resp = processar_pedido(pedido, rede_demo, regras_demo)
    custos = [r["custo"]["centavos"] for r in resp["rotas"]]
    assert custos == [500, 500]
    assert resp["descartes"] == {"orcamento_excedido": 1}


def test_t_i06_origem_fora_da_area(rede_demo, regras_demo):
    pedido = {
        "origem": {"lat": -22.9, "lon": -43.2},
        "destino": {"lat": D1[0], "lon": D1[1]},
        "partida": PARTIDA_ISO,
    }
    resp = processar_pedido(pedido, rede_demo, regras_demo)
    assert resp["rotas"] == []
    assert resp["erro"]["codigo"] == "origem_fora_da_area_piloto"


def test_t_i07_erros_validacao_pedido(rede_demo, regras_demo):
    # Pedido vazio
    resp1 = processar_pedido({}, rede_demo, regras_demo)
    assert resp1["erro"]["codigo"] == "origem_invalida"

    # Partida textual não-ISO
    resp2 = processar_pedido(
        {
            "origem": {"lat": O[0], "lon": O[1]},
            "destino": {"lat": D1[0], "lon": D1[1]},
            "partida": "ontem de manhã",
        },
        rede_demo,
        regras_demo,
    )
    assert resp2["erro"]["codigo"] == "partida_invalida"

    # Preferências inválidas
    resp3 = processar_pedido(
        {
            "origem": {"lat": O[0], "lon": O[1]},
            "destino": {"lat": D1[0], "lon": D1[1]},
            "partida": PARTIDA_ISO,
            "necessidades": {"caminhada_max_m": 99999},
        },
        rede_demo,
        regras_demo,
    )
    assert resp3["erro"]["codigo"] == "preferencias_invalidas"


def test_t_i08_madrugada_sem_trajeto(rede_demo, regras_demo):
    pedido = {
        "origem": {"lat": O[0], "lon": O[1]},
        "destino": {"lat": D1[0], "lon": D1[1]},
        "partida": "2026-11-10T00:40:00",
    }
    resp = processar_pedido(pedido, rede_demo, regras_demo)
    assert resp["rotas"] == []
    assert resp["erro"]["codigo"] == "sem_trajeto"

def test_t_i09_acessibilidade_gancho_padrao(rede_demo, regras_demo):
    """
    Sem um verificador de acessibilidade, a compatibilidade
    permanece desconhecida e as rotas não são recomendadas
    para quem solicitou passagem sem degraus.
    """
    pedido = {
        "origem": {"lat": O[0], "lon": O[1]},
        "destino": {"lat": D1[0], "lon": D1[1]},
        "partida": PARTIDA_ISO,
        "necessidades": {
            "acessibilidade": ["sem_degraus"]
        },
    }

    resp = processar_pedido(
        pedido,
        rede_demo,
        regras_demo,
    )

    # Nenhuma alternativa foi confirmada como compatível.
    assert resp["n_rotas"] == 0
    assert resp["rotas"] == []

    # O sistema explica por que não apresentou alternativas.
    assert resp["erro"] is not None
    assert resp["erro"]["codigo"] == "nenhuma_rota_atende"

    # Confirma que houve bloqueio por falta de confirmação.
    assert (
        resp["descartes"].get(
            "acessibilidade_nao_confirmada", 0
        ) > 0
    )

def test_t_i10_acessibilidade_filtro_m1(rede_demo, regras_demo):
    pedido = {
        "origem": {"lat": O[0], "lon": O[1]},
        "destino": {"lat": D1[0], "lon": D1[1]},
        "partida": PARTIDA_ISO,
        "necessidades": {"acessibilidade": ["sem_degraus"]},
    }

    def gancho(rota, nec):
        if "M1" in rota.linhas:
            return ACESS_INCOMPATIVEL
        return ACESS_COMPATIVEL

    resp = processar_pedido(pedido, rede_demo, regras_demo, verificar_acessibilidade=gancho)
    assert resp["n_rotas"] == 2
    for r in resp["rotas"]:
        assert r["acessibilidade"] == ACESS_COMPATIVEL
    assert resp["descartes"] == {"acessibilidade_incompativel": 1}


def test_t_i11_acessibilidade_resposta_desconhecida(rede_demo, regras_demo):
    pedido = {
        "origem": {"lat": O[0], "lon": O[1]},
        "destino": {"lat": D1[0], "lon": D1[1]},
        "partida": PARTIDA_ISO,
        "necessidades": {"acessibilidade": ["sem_degraus"]},
    }
    gancho = lambda rota, nec: "TALVEZ"
    resp = processar_pedido(pedido, rede_demo, regras_demo, verificar_acessibilidade=gancho)
    for r in resp["rotas"]:
        assert r["acessibilidade"] == ACESS_NAO_VERIFICADA


def test_t_i12_acessibilidade_todas_incompativeis(rede_demo, regras_demo):
    pedido = {
        "origem": {"lat": O[0], "lon": O[1]},
        "destino": {"lat": D1[0], "lon": D1[1]},
        "partida": PARTIDA_ISO,
        "necessidades": {"acessibilidade": ["sem_degraus"]},
    }
    gancho = lambda rota, nec: ACESS_INCOMPATIVEL
    resp = processar_pedido(pedido, rede_demo, regras_demo, verificar_acessibilidade=gancho)
    assert resp["rotas"] == []
    assert resp["erro"]["codigo"] == "nenhuma_rota_atende"


def test_t_i13_o_para_d3_integracao(rede_demo, regras_demo):
    pedido = {
        "origem": {"lat": O[0], "lon": O[1]},
        "destino": {"lat": D3[0], "lon": D3[1]},
        "partida": PARTIDA_ISO,
    }
    resp = processar_pedido(pedido, rede_demo, regras_demo)
    assert resp["n_rotas"] == 1
    r = resp["rotas"][0]
    assert r["baldeacoes"] == 1
    assert r["custo"]["centavos"] == 520


def test_t_i14_o_para_d3_sem_regra_metro_onibus(rede_demo, regras_demo):
    regras_sem_chave = copy.deepcopy(regras_demo)
    regras_sem_chave[0]["integracao_adicional"].pop("metro>onibus", None)
    pedido = {
        "origem": {"lat": O[0], "lon": O[1]},
        "destino": {"lat": D3[0], "lon": D3[1]},
        "partida": PARTIDA_ISO,
    }
    resp = processar_pedido(pedido, rede_demo, regras_sem_chave)
    assert resp["n_rotas"] == 1
    r = resp["rotas"][0]
    assert r["custo"]["centavos"] is None
    assert r["custo"]["confirmado"] is False
    assert any("Tarifa não confirmada" in m for m in r["motivos"])
    assert "tarifa não confirmada" in resp["aviso"].lower()


def test_t_i15_json_dumps(rede_demo, regras_demo):
    pedido = {
        "origem": {"lat": O[0], "lon": O[1]},
        "destino": {"lat": D1[0], "lon": D1[1]},
        "partida": PARTIDA_ISO,
    }
    resp = processar_pedido(pedido, rede_demo, regras_demo)
    serializado = json.dumps(resp)
    assert isinstance(serializado, str)


def test_t_i16_fuso_horario(rede_demo, regras_demo):
    pedido_utc = {
        "origem": {"lat": O[0], "lon": O[1]},
        "destino": {"lat": D1[0], "lon": D1[1]},
        "partida": "2026-11-09T11:00:00+00:00",
    }
    pedido_local = {
        "origem": {"lat": O[0], "lon": O[1]},
        "destino": {"lat": D1[0], "lon": D1[1]},
        "partida": PARTIDA_ISO,
    }
    resp_utc = processar_pedido(pedido_utc, rede_demo, regras_demo)
    resp_local = processar_pedido(pedido_local, rede_demo, regras_demo)
    assert resp_utc["n_rotas"] == resp_local["n_rotas"]
    assert resp_utc["rotas"][0]["saida"] == resp_local["rotas"][0]["saida"]


def test_t_i17_nenhuma_palavra_proibida(rede_demo, regras_demo):
    cenarios = [
        {"origem": {"lat": O[0], "lon": O[1]}, "destino": {"lat": D1[0], "lon": D1[1]}, "partida": PARTIDA_ISO},
        {"origem": {"lat": O[0], "lon": O[1]}, "destino": {"lat": D3[0], "lon": D3[1]}, "partida": PARTIDA_ISO},
        {
            "origem": {"lat": O[0], "lon": O[1]},
            "destino": {"lat": D1[0], "lon": D1[1]},
            "partida": PARTIDA_ISO,
            "necessidades": {"acessibilidade": ["sem_degraus"]},
        },
    ]
    for pedido in cenarios:
        resp = processar_pedido(pedido, rede_demo, regras_demo)
        if resp.get("aviso"):
            assert not PALAVRAS_PROIBIDAS.search(resp["aviso"])
        for r in resp.get("rotas", []):
            for m in r.get("motivos", []):
                assert not PALAVRAS_PROIBIDAS.search(m)
# Integração do nosso avaliador com o motor de recomendação.
# Todos os dados de acessibilidade destes testes são simulados.

@pytest.mark.parametrize(
    "passagem, motivo_bloqueio",
    [
        (True, None),
        (None, "acessibilidade_nao_confirmada"),
        (False, "acessibilidade_incompativel"),
    ],
    ids=[
        "passagem_confirmada",
        "informacao_ausente",
        "barreira_conhecida",
    ],
)
def test_adaptador_acessibilidade_no_motor(
    rede_demo,
    regras_demo,
    passagem,
    motivo_bloqueio,
):
    from backend.src.integracao_acessibilidade import (
        criar_verificador_acessibilidade,
    )

    pedido = {
        "origem": {"lat": O[0], "lon": O[1]},
        "destino": {"lat": D1[0], "lon": D1[1]},
        "partida": PARTIDA_ISO,
        "necessidades": {
            "acessibilidade": ["sem_degraus"]
        },
    }

    trechos_consultados = []

    def consultar_passagem(trecho):
        # Neste cenário, todos os trechos recebem o mesmo
        # valor simulado: True, False ou None.
        trechos_consultados.append(trecho.tipo)
        return passagem

    verificar = criar_verificador_acessibilidade(
        consultar_passagem
    )

    resposta = processar_pedido(
        pedido,
        rede_demo,
        regras_demo,
        verificar_acessibilidade=verificar,
    )

    # Confirma que o motor realmente chamou nosso adaptador.
    assert len(trechos_consultados) > 0

    if motivo_bloqueio is None:
        assert resposta["erro"] is None
        assert 1 <= resposta["n_rotas"] <= 3

        for rota in resposta["rotas"]:
            assert rota["acessibilidade"] == ACESS_COMPATIVEL

            # Acessibilidade confirmada não cria uma
            # pontuação de segurança criminal.
            assert rota["seguranca"]["exposicao"] is None

        assert "tempo" in resposta["criterios_usados"]
        assert "custo" in resposta["criterios_usados"]
        assert "exposicao" not in resposta["criterios_usados"]

    else:
        assert resposta["n_rotas"] == 0
        assert resposta["rotas"] == []
        assert resposta["erro"]["codigo"] == "nenhuma_rota_atende"

        assert (
            resposta["descartes"].get(motivo_bloqueio, 0) > 0
        )# Fluxo completo com base JSON simulada:
# leitura -> validade -> adaptador -> seleção de rotas.

@pytest.mark.parametrize(
    "id_registro, data_consulta, motivo_bloqueio",
    [
        (
            "TRECHO_SIMULADO_01",
            "2026-11-30",
            None,
        ),
        (
            "TRECHO_SIMULADO_01",
            "2026-12-07",
            "acessibilidade_nao_confirmada",
        ),
        (
            "TRECHO_SIMULADO_02",
            "2026-11-30",
            "acessibilidade_incompativel",
        ),
        (
            "TRECHO_SIMULADO_03",
            "2026-11-30",
            "acessibilidade_nao_confirmada",
        ),
    ],
    ids=[
        "json_com_passagem_valida",
        "json_com_informacao_vencida",
        "json_com_barreira",
        "json_sem_informacao",
    ],
)
def test_base_json_no_motor(
    rede_demo,
    regras_demo,
    id_registro,
    data_consulta,
    motivo_bloqueio,
):
    from datetime import date

    from backend.src.acessibilidade_com_base import (
        criar_verificador_com_base,
    )
    from backend.src.base_acessibilidade import (
        carregar_base_acessibilidade,
    )

    caminho = (
        Path(__file__).resolve().parents[2]
        / "data"
        / "acessibilidade_simulada.json"
    )

    base = carregar_base_acessibilidade(caminho)
    base_original = copy.deepcopy(base)

    trechos_consultados = []

    def identificar_trecho(trecho):
        """
        Associação uniforme exclusiva deste teste.

        Todos os trechos recebem a mesma condição simulada.
        Não utilizar esta associação na aplicação real.
        """
        trechos_consultados.append(trecho.tipo)
        return id_registro

    verificar = criar_verificador_com_base(
        base,
        identificar_trecho,
        date.fromisoformat(data_consulta),
        permitir_simulada=True,
    )

    pedido = {
        "origem": {"lat": O[0], "lon": O[1]},
        "destino": {"lat": D1[0], "lon": D1[1]},
        "partida": f"{data_consulta}T08:00:00",
        "necessidades": {
            "acessibilidade": ["sem_degraus"]
        },
    }

    resposta = processar_pedido(
        pedido,
        rede_demo,
        regras_demo,
        verificar_acessibilidade=verificar,
    )

    # Garante que havia trechos e que a consulta foi executada.
    assert len(trechos_consultados) > 0

    # A avaliação não deve modificar os registros da base.
    assert base == base_original

    if motivo_bloqueio is None:
        assert resposta["erro"] is None
        assert 1 <= resposta["n_rotas"] <= 3

        for rota in resposta["rotas"]:
            assert rota["acessibilidade"] == ACESS_COMPATIVEL
            assert rota["seguranca"]["exposicao"] is None

    else:
        assert resposta["n_rotas"] == 0
        assert resposta["rotas"] == []
        assert resposta["erro"]["codigo"] == "nenhuma_rota_atende"

        assert (
            resposta["descartes"].get(motivo_bloqueio, 0) > 0
        )