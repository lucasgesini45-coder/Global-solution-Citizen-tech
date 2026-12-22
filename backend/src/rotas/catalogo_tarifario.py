"""Catálogo versionado de vigências tarifárias municipais e metroferroviárias."""
from datetime import date, datetime
from functools import lru_cache
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo

SP = ZoneInfo("America/Sao_Paulo")
CAMINHO_CATALOGO = Path(__file__).resolve().parents[2] / "data" / "tarifas_municipais_rmsp.json"
PERFIS_OBRIGATORIOS = ("comum", "vale_transporte", "estudante")
CAMPOS_VALORES = ("onibus", "trilhos", "integrada")
PADRAO_FERIADO = re.compile(r"^\d{2}-\d{2}$")


def _validar_data(valor, campo):
    if not isinstance(valor, str):
        raise ValueError(f"Campo '{campo}' ausente ou inválido.")
    try:
        return date.fromisoformat(valor)
    except ValueError as exc:
        raise ValueError(f"Data inválida em '{campo}': {valor}") from exc


def _validar_vigencia(entrada):
    if not isinstance(entrada, dict):
        raise ValueError("Entrada de vigência deve ser um objeto.")
    inicio = _validar_data(entrada.get("inicio"), "inicio")
    verificado_em = _validar_data(entrada.get("verificado_em"), "verificado_em")
    revisar_ate = _validar_data(entrada.get("revisar_ate"), "revisar_ate")
    fonte = entrada.get("fonte")
    if not isinstance(fonte, str) or not fonte.strip():
        raise ValueError("Campo 'fonte' ausente ou inválido.")

    valores_brutos = entrada.get("valores")
    if not isinstance(valores_brutos, dict):
        raise ValueError("Campo 'valores' ausente ou inválido.")
    valores = {}
    for perfil in PERFIS_OBRIGATORIOS:
        bloco = valores_brutos.get(perfil)
        if not isinstance(bloco, dict):
            raise ValueError(f"Perfil '{perfil}' ausente ou inválido em 'valores'.")
        valores[perfil] = {}
        for chave in CAMPOS_VALORES:
            v = bloco.get(chave)
            if isinstance(v, bool) or not isinstance(v, int) or v < 0:
                raise ValueError(f"Valor inválido em '{perfil}.{chave}'.")
            valores[perfil][chave] = v

    domingo_gratuito = entrada.get("domingo_gratuito")
    if not isinstance(domingo_gratuito, bool):
        raise ValueError("Campo 'domingo_gratuito' ausente ou inválido.")

    feriados_brutos = entrada.get("feriados_gratuitos")
    if not isinstance(feriados_brutos, list):
        raise ValueError("Campo 'feriados_gratuitos' ausente ou inválido.")
    feriados = []
    for item in feriados_brutos:
        if not isinstance(item, str) or not PADRAO_FERIADO.fullmatch(item):
            raise ValueError(f"Feriado inválido em 'feriados_gratuitos': {item}")
        feriados.append(item)

    return {
        "inicio": inicio,
        "verificado_em": verificado_em,
        "revisar_ate": revisar_ate,
        "fonte": fonte.strip(),
        "valores": valores,
        "domingo_gratuito": domingo_gratuito,
        "feriados_gratuitos": tuple(feriados),
    }


def validar_catalogo(dados):
    if not isinstance(dados, dict):
        raise ValueError("Catálogo tarifário deve ser um objeto JSON.")
    vigencias = dados.get("vigencias")
    if not isinstance(vigencias, list) or not vigencias:
        raise ValueError("Campo 'vigencias' ausente ou vazio.")
    return tuple(_validar_vigencia(entrada) for entrada in vigencias)


@lru_cache(maxsize=4)
def carregar_catalogo(caminho=None):
    destino = Path(caminho) if caminho is not None else CAMINHO_CATALOGO
    conteudo = json.loads(destino.read_text(encoding="utf-8"))
    return validar_catalogo(conteudo)


def vigencia_em(dia, hoje=None, vigencias=None):
    """Retorna a vigência de maior início <= dia, se dia e hoje <= revisar_ate."""
    if dia is None:
        return None
    catalogo = vigencias if vigencias is not None else carregar_catalogo()
    candidatos = [v for v in catalogo if v["inicio"] <= dia]
    if not candidatos:
        return None
    escolhida = max(candidatos, key=lambda v: v["inicio"])
    data_atual = hoje if hoje is not None else datetime.now(SP).date()
    if dia <= escolhida["revisar_ate"] and data_atual <= escolhida["revisar_ate"]:
        return escolhida
    return None
