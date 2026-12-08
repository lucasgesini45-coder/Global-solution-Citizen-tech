"""Diagnóstico rastreável do fluxo experimental de passagem sem degraus."""
from collections import Counter
from datetime import date, datetime

from backend.src.associacao_acessibilidade import chave_do_trecho, criar_identificador
from backend.src.acessibilidade_com_base import criar_verificador_com_base
from backend.src.base_acessibilidade import consultar_acessibilidade, validar_base_acessibilidade
from backend.src.rotas.contratos import Rota

ACOES = {
    'IDENTIFICACAO_INSUFICIENTE': 'Completar a identificação e a geometria do trecho antes de associar evidências.',
    'SEM_ASSOCIACAO': 'Documentar a correspondência exata entre o trecho e um registro da base.',
    'TRECHO_NAO_ENCONTRADO': 'Corrigir a associação ou cadastrar o registro com sua evidência.',
    'INFORMACAO_AUSENTE': 'Obter evidência da condição de passagem, com fonte, data e validade.',
    'VERIFICACAO_FUTURA': 'Conferir a data de verificação; não utilizar informação futura.',
    'INFORMACAO_VENCIDA': 'Reverificar a condição; não prorrogar a validade sem nova evidência.',
    'BARREIRA_INFORMADA': 'Pesquisar uma alternativa e verificar seus acessos. Não recomendar este trecho como livre de degraus.',
    'PASSAGEM_INFORMADA': 'Preservar a fonte e acompanhar a validade; não extrapolar para outros requisitos.',
}


def diagnosticar_cobertura(rota, base, associacoes, data_consulta, *,
                          necessidades=frozenset({'sem_degraus'}), permitir_simulada=False):
    """Liga identificação exata, validade e avaliação, sem liberar rotas reais.

    O leitor atual aceita somente SIMULADA, com autorização explícita.
    Retorna objetos JSON independentes; não altera rota, base ou associações.
    Datas e fontes são declarações do registro, não verificação em campo.
    """
    if permitir_simulada is not True:
        raise ValueError('Diagnóstico simulado: exige permitir_simulada=True.')
    if not isinstance(rota, Rota) or not isinstance(rota.trechos, list):
        raise ValueError('Informe uma Rota com lista de trechos.')
    if isinstance(data_consulta, datetime):
        data_consulta = data_consulta.date()
    if not isinstance(data_consulta, date):
        raise ValueError('data_consulta deve ser date ou datetime.')
    if not isinstance(necessidades, (set, frozenset, list, tuple)) or any(
        not isinstance(n, str) or not n.strip() or n != n.strip() for n in necessidades
    ):
        raise ValueError('Necessidades devem ser uma coleção de nomes não vazios.')
    necessidades = frozenset(necessidades)
    validar_base_acessibilidade(base)
    identificar = criar_identificador(associacoes)
    verificar = criar_verificador_com_base(base, identificar, data_consulta, permitir_simulada=True)
    detalhes = []
    contagens = Counter()
    for numero, trecho in enumerate(rota.trechos, 1):
        chave = chave_do_trecho(trecho)
        identificador = identificar(trecho) if chave is not None else None
        evidencia = {'fonte': None, 'data_verificacao': None, 'valido_ate': None,
                     'passagem_sem_degraus': None}
        if chave is None:
            motivo = 'IDENTIFICACAO_INSUFICIENTE'
        elif identificador is None:
            motivo = 'SEM_ASSOCIACAO'
        else:
            consulta = consultar_acessibilidade(base, identificador, data_consulta)
            evidencia = {campo: consulta[campo] for campo in evidencia}
            motivo = consulta['motivo']
            if motivo == 'INFORMACAO_DENTRO_DA_VALIDADE':
                motivo = 'PASSAGEM_INFORMADA' if consulta['passagem_sem_degraus'] else 'BARREIRA_INFORMADA'
        contagens[motivo] += 1
        detalhes.append({'id_na_rota': f'T{numero}', 'tipo': trecho.tipo,
                         'descricao': f'{trecho.de} até {trecho.para}',
                         'id_registro': identificador, 'motivo': motivo,
                         **evidencia, 'acao_sugerida': ACOES[motivo]})
    passagens = contagens['PASSAGEM_INFORMADA']
    barreiras = contagens['BARREIRA_INFORMADA']
    return {
        'versao_relatorio': '1.0', 'tipo_base': base['tipo_base'],
        'criterio': base['criterio'], 'data_consulta': data_consulta.isoformat(),
        'necessidades': sorted(necessidades),
        'requisitos_nao_avaliados': sorted(necessidades - {'sem_degraus'}),
        'status_avaliacao_simulada': verificar(rota, necessidades),
        'uso_operacional_autorizado': False,
        'resumo': {'total_trechos': len(detalhes), 'passagens_informadas': passagens,
                   'barreiras_informadas': barreiras,
                   'trechos_pendentes': len(detalhes) - passagens - barreiras,
                   'por_motivo': dict(contagens)},
        'trechos': detalhes,
        'limitacoes': [
            'Dados simulados: este relatório não autoriza recomendar uma rota real.',
            'Avalia somente passagem sem degraus, não acessibilidade universal ou segurança criminal.',
            'Fonte e validade declaradas não comprovam condições físicas atuais.',
            'Uma barreira vencida passa a ser informação desconhecida, nunca passagem confirmada.',
        ],
    }
