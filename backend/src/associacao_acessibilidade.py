from backend.src.geografia import validar_coordenadas
from backend.src.rotas.contratos import Trecho


def chave_do_trecho(trecho):
    """
    Identifica um trecho no contexto da rede utilizada.

    A geometria mantém a ordem dos pontos e não é arredondada.
    Esta chave não comprova acessibilidade.
    """
    if not isinstance(trecho, Trecho):
        raise ValueError("O objeto deve ser um Trecho do motor.")

    if trecho.tipo not in ("caminhada", "espera", "transporte"):
        raise ValueError("Tipo de trecho não suportado.")

    campos = (
        trecho.tipo,
        trecho.de,
        trecho.para,
        trecho.modal,
        trecho.operador,
        trecho.linha_id,
        trecho.viagem_id,
        trecho.parada_de,
        trecho.parada_para,
    )

    for valor in campos:
        if valor is not None and not isinstance(valor, str):
            raise ValueError(
                "Os campos de identificação devem ser textos ou None."
            )

    for valor in (trecho.de, trecho.para):
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError("Origem e destino devem ser informados.")

    if not isinstance(trecho.geometria, (list, tuple)):
        raise ValueError("A geometria deve ser uma lista ou tupla.")

    pontos = []

    for ponto in trecho.geometria:
        if not isinstance(ponto, (list, tuple)) or len(ponto) != 2:
            raise ValueError(
                "Cada ponto deve conter latitude e longitude."
            )

        latitude, longitude = ponto
        validar_coordenadas(latitude, longitude)
        pontos.append((float(latitude), float(longitude)))

    # Não associa caminhadas apenas pelos nomes dos extremos.
    if trecho.tipo == "caminhada":
        if len(set(pontos)) < 2:
            return None

    # Espera exige identificação da parada.
    if trecho.tipo == "espera":
        if not trecho.parada_de:
            return None

    # Transporte exige identificação da viagem e das paradas.
    if trecho.tipo == "transporte":
        obrigatorios = (
            trecho.operador,
            trecho.linha_id,
            trecho.viagem_id,
            trecho.parada_de,
            trecho.parada_para,
        )

        if not all(
            isinstance(valor, str) and valor.strip()
            for valor in obrigatorios
        ):
            return None

    return campos + (tuple(pontos),)


def criar_identificador(associacoes):
    """
    Recebe pares: (trecho_documentado, id_do_registro_na_base).

    Devolve uma função que identifica trechos equivalentes.
    Ausência de correspondência retorna None.
    """
    if not isinstance(associacoes, list):
        raise ValueError("As associações devem ser uma lista.")

    indice = {}

    for associacao in associacoes:
        if (
            not isinstance(associacao, (list, tuple))
            or len(associacao) != 2
        ):
            raise ValueError(
                "Cada associação deve conter trecho e identificador."
            )

        trecho, identificador = associacao

        if (
            not isinstance(identificador, str)
            or not identificador.strip()
            or identificador != identificador.strip()
        ):
            raise ValueError("Identificador da base inválido.")

        chave = chave_do_trecho(trecho)

        if chave is None:
            raise ValueError(
                "O trecho não possui identificação suficiente."
            )

        if chave in indice:
            raise ValueError(
                "Existe mais de uma associação para o mesmo trecho."
            )

        indice[chave] = identificador

    def identificar(trecho):
        chave = chave_do_trecho(trecho)

        if chave is None:
            return None

        return indice.get(chave)

    return identificar