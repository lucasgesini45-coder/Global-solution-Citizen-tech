"""Rascunhos de evidências: triagem documental, sem aprovação operacional."""
from collections import Counter, defaultdict
from datetime import date
from backend.src.base_acessibilidade import ler_data_iso

TEXTOS = ('id_evidencia', 'id_trecho', 'descricao_local', 'escopo_observado',
          'referencia_fonte', 'responsavel_coleta', 'responsavel_revisao', 'justificativa_validade')
CONDICOES = ('SEM_DEGRAUS', 'COM_DEGRAUS', 'DESCONHECIDA')
FONTES = ('VISTORIA', 'PUBLICACAO_OPERADOR', 'RELATO_USUARIO')


def criar_modelo_coleta():
    registro = {campo: '' for campo in TEXTOS}
    registro.update(tipo_fonte='', condicao='DESCONHECIDA', data_observacao='',
                    valido_ate='', observacoes='')
    return {'versao_esquema': '1.0', 'tipo_documento': 'COLETA_PENDENTE',
            'criterio': 'PASSAGEM_SEM_DEGRAUS', 'registros': [registro]}


def avaliar_coleta(documento, data_consulta):
    """Retorna lacunas e conflitos. Nunca transforma declarações em prova.

    Datas futuras/vencidas e rascunhos são relatados. Estrutura inválida,
    identificadores de evidência repetidos e valores fora do contrato geram erro.
    A data é explícita para reprodutibilidade. Entradas não são alteradas.
    """
    if type(data_consulta) is not date:
        raise ValueError('data_consulta deve ser date.')
    if not isinstance(documento, dict) or documento.get('versao_esquema') != '1.0' or documento.get('tipo_documento') != 'COLETA_PENDENTE' or documento.get('criterio') != 'PASSAGEM_SEM_DEGRAUS':
        raise ValueError('Documento de coleta não suportado.')
    registros = documento.get('registros')
    if not isinstance(registros, list):
        raise ValueError('registros deve ser uma lista.')
    vistos = set()
    detalhes = []
    por_trecho = defaultdict(list)
    for posicao, registro in enumerate(registros, 1):
        if not isinstance(registro, dict):
            raise ValueError(f'Registro {posicao}: deve ser um objeto.')
        faltantes = []
        for campo in (*TEXTOS, 'tipo_fonte', 'condicao', 'data_observacao', 'valido_ate'):
            valor = registro.get(campo, '')
            if not isinstance(valor, str):
                raise ValueError(f'Registro {posicao}: {campo} deve ser texto.')
            if valor != valor.strip():
                raise ValueError(f'Registro {posicao}: remova espaços nas extremidades de {campo}.')
            if not valor:
                faltantes.append(campo)
        identificador = registro.get('id_evidencia', '')
        if identificador:
            if identificador in vistos:
                raise ValueError(f'id_evidencia repetido: {identificador}.')
            vistos.add(identificador)
        condicao = registro.get('condicao', '')
        tipo_fonte = registro.get('tipo_fonte', '')
        if condicao and condicao not in CONDICOES:
            raise ValueError(f'Registro {posicao}: condição não suportada.')
        if tipo_fonte and tipo_fonte not in FONTES:
            raise ValueError(f'Registro {posicao}: tipo de fonte não suportado.')
        observacao = ler_data_iso(registro['data_observacao'], 'data_observacao') if registro.get('data_observacao') else None
        validade = ler_data_iso(registro['valido_ate'], 'valido_ate') if registro.get('valido_ate') else None
        if observacao and validade and validade < observacao:
            raise ValueError(f'Registro {posicao}: validade anterior à observação.')
        if faltantes:
            situacao = 'PREENCHIMENTO_PENDENTE'
        elif observacao > data_consulta:
            situacao = 'DATA_FUTURA'
        elif validade < data_consulta:
            situacao = 'INFORMACAO_VENCIDA'
        elif condicao == 'DESCONHECIDA':
            situacao = 'CONDICAO_DESCONHECIDA'
        else:
            situacao = 'PENDENTE_REVISAO'
        detalhe = {'posicao': posicao, 'id_evidencia': identificador or None,
                   'id_trecho': registro.get('id_trecho') or None,
                   'condicao_declarada': condicao or None, 'situacao': situacao,
                   'campos_pendentes': faltantes,
                   'responsavel_revisao': registro.get('responsavel_revisao') or None,
                   'referencia_fonte': registro.get('referencia_fonte') or None,
                   'data_observacao': registro.get('data_observacao') or None,
                   'valido_ate': registro.get('valido_ate') or None}
        detalhes.append(detalhe)
        if situacao == 'PENDENTE_REVISAO':
            por_trecho[detalhe['id_trecho']].append(detalhe)
    for grupo in por_trecho.values():
        if len({item['condicao_declarada'] for item in grupo}) > 1:
            for item in grupo:
                item['situacao'] = 'CONFLITO_ENTRE_FONTES'
    return {'data_consulta': data_consulta.isoformat(), 'uso_operacional_autorizado': False,
            'total_registros': len(detalhes),
            'por_situacao': dict(Counter(item['situacao'] for item in detalhes)),
            'registros': detalhes,
            'aviso': 'Triagem documental. Mesmo registros completos exigem revisão da fonte, do escopo e da associação ao trecho. Não libera rotas reais.'}
