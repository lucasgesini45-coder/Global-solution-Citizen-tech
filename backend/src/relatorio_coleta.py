"""Fichas HTML locais para revisão documental, sem executar conteúdo da coleta."""
from html import escape

from backend.src.coleta_acessibilidade import avaliar_coleta


ROTULOS = {
    'id_evidencia': 'Identificador da evidência',
    'id_trecho': 'Identificador do trecho (associação a revisar)',
    'descricao_local': 'Local e acesso',
    'escopo_observado': 'O que foi efetivamente observado',
    'tipo_fonte': 'Tipo da fonte',
    'referencia_fonte': 'Referência da evidência',
    'condicao': 'Condição declarada',
    'data_observacao': 'Data da observação',
    'valido_ate': 'Validade proposta',
    'justificativa_validade': 'Justificativa da validade',
    'responsavel_coleta': 'Responsável pela coleta',
    'responsavel_revisao': 'Responsável pela revisão (não comprova revisão)',
    'observacoes': 'Observações',
}
SITUACOES = {
    'PREENCHIMENTO_PENDENTE': 'Preenchimento pendente',
    'DATA_FUTURA': 'Data de observação futura',
    'INFORMACAO_VENCIDA': 'Informação vencida',
    'CONDICAO_DESCONHECIDA': 'Condição desconhecida',
    'PENDENTE_REVISAO': 'Pendente de revisão humana',
    'CONFLITO_ENTRE_FONTES': 'Conflito entre fontes',
}


def _texto(valor):
    return escape(str(valor)) if valor is not None and valor != '' else 'Não informado'


def _lista_textos(documento, campo):
    valores = documento.get(campo, [])
    if not isinstance(valores, list) or any(not isinstance(v, str) for v in valores):
        raise ValueError(f'{campo} deve ser uma lista de textos.')
    return ''.join('<li>' + _texto(v) + '</li>' for v in valores)


def gerar_relatorio_coleta(documento, data_consulta):
    """Valida a coleta e renderiza todos os registros, sem alterá-los ou aprová-los."""
    analise = avaliar_coleta(documento, data_consulta)
    pendencias = _lista_textos(documento, 'pendencias_planejamento')
    limitacoes = _lista_textos(documento, 'limitacoes')
    contexto = documento.get('contexto_trajeto', {})
    if not isinstance(contexto, dict):
        raise ValueError('contexto_trajeto deve ser um objeto.')
    partes = ['''<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>RotaViva — fichas de coleta de acessibilidade</title>
<style>
body{font:18px/1.55 system-ui,sans-serif;color:#172c3d;background:#fff;margin:0}
main{max-width:900px;margin:auto;padding:24px}h1{font-size:1.8rem}h2{font-size:1.4rem}
.aviso{border:2px solid #8a4b08;padding:16px;background:#fff6e7}
article{border:1px solid #788795;border-radius:8px;margin:24px 0;padding:20px}
dt{font-weight:700;margin-top:12px}dd{margin:0;white-space:pre-wrap;overflow-wrap:anywhere}
a{color:#004e86}a:focus-visible{outline:3px solid #004e86;outline-offset:3px}
.anotacoes{min-height:80px;border-bottom:1px solid #788795}
@media(max-width:600px){main{padding:16px}article{padding:14px}}
@media print{main{max-width:none;padding:0}nav{display:none}article{break-before:page;border:0;padding:0}h2,dt{break-after:avoid}.aviso{background:none}.anotacoes{min-height:120px}}
</style></head><body><main>
<h1>Fichas de coleta de acessibilidade</h1>
<p class="aviso"><strong>Uso operacional não autorizado.</strong> Este relatório não libera rotas reais.
Preenchimento completo não significa acessibilidade confirmada. O critério é somente passagem sem degraus.</p>
<p>Relatório somente para leitura. Para imprimir ou salvar em PDF, use o menu de impressão do navegador.
Anotações no papel precisam ser transcritas para o JSON e validadas novamente. Esta página não salva alterações.</p>
<p>Compartilhe apenas com a equipe autorizada: as fichas podem conter locais, trajetos e referências de evidências.</p>''']
    partes.append('<p>Data da triagem: ' + _texto(analise['data_consulta']) + '</p>')
    partes.append('<h2>Resumo documental</h2><p>Total de registros: ' + str(analise['total_registros']) + '</p><ul>')
    for situacao, total in analise['por_situacao'].items():
        partes.append('<li>' + SITUACOES[situacao] + ': ' + str(total) + '</li>')
    partes.append('</ul>')
    if not analise['total_registros']:
        partes.append('<p class="aviso">Coleta vazia: não representa cobertura de acessibilidade.</p>')
    if contexto:
        partes.append('<h2>Contexto do planejamento</h2><dl>')
        for campo, rotulo in [('alternativa_selecionada', 'Alternativa exportada'),
                              ('exportado_em', 'Data da exportação (não é data de vistoria)'),
                              ('fonte_planejamento', 'Fonte do planejamento (não é evidência física)'),
                              ('quantidade_etapas_provedor', 'Etapas informadas pelo provedor'),
                              ('quantidade_etapas_sem_geometria', 'Etapas sem geometria na exportação'),
                              ('aviso_provedor', 'Aviso do provedor')]:
            partes.append('<dt>' + rotulo + '</dt><dd>' + _texto(contexto.get(campo)) + '</dd>')
        partes.append('</dl><p>T1, T2 etc. são referências locais desta exportação, não identificadores estáveis nem associações aprovadas.</p>')
        selecao = contexto.get('selecao_usuario') or {}
        if not isinstance(selecao, dict):
            raise ValueError('selecao_usuario deve ser um objeto.')
        partes.append('<h3>Endereços selecionados na consulta</h3><p>Contexto informado no aplicativo. Não confirma a porta exata ou passagem sem degraus.</p><dl>')
        for extremo, rotulo in [('origem', 'Origem'), ('destino', 'Destino')]:
            ponto = selecao.get(extremo) or {}
            if not isinstance(ponto, dict):
                raise ValueError('Ponto selecionado deve ser um objeto.')
            partes.append('<dt>' + rotulo + '</dt><dd>' + _texto(ponto.get('nome')) + '</dd>')
            for campo in ('fonte', 'aviso_numero', 'aviso_localizacao'):
                if ponto.get(campo):
                    partes.append('<dt>' + _texto(campo.replace('_', ' ')) + '</dt><dd>' + _texto(ponto[campo]) + '</dd>')
            acesso = ponto.get('acesso_documentado') or {}
            if not isinstance(acesso, dict):
                raise ValueError('Acesso selecionado deve ser um objeto.')
            for campo in ('nome', 'endereco', 'detalhe', 'fonte', 'aviso'):
                if acesso.get(campo):
                    partes.append('<dt>Acesso selecionado — ' + campo + '</dt><dd>' + _texto(acesso[campo]) + '</dd>')
            if ponto.get('entrada_mapa') is True:
                partes.append('<dd>Entrada selecionada no mapa; abertura e acessibilidade não verificadas.</dd>')
        partes.append('</dl>')
    if pendencias:
        partes.append('<h2>Pendências do planejamento</h2><ul>' + pendencias + '</ul>')
    if limitacoes:
        partes.append('<h2>Limitações</h2><ul>' + limitacoes + '</ul>')
    partes.append('<nav aria-label="Índice das fichas"><h2>Fichas</h2><ul>')
    for detalhe in analise['registros']:
        n = detalhe['posicao']
        partes.append(f'<li><a href="#ficha-{n}">Ficha {n}</a> — ' + SITUACOES[detalhe['situacao']] + '</li>')
    partes.append('</ul></nav>')
    for registro, detalhe in zip(documento['registros'], analise['registros']):
        n = detalhe['posicao']
        partes.append(f'<article id="ficha-{n}"><h2>Ficha {n}</h2><p><strong>' + SITUACOES[detalhe['situacao']] + '</strong></p><dl>')
        for campo, rotulo in [('referencia_etapa_local', 'Referência local'), ('categoria_planejamento', 'Categoria'), ('escopo_planejado', 'O que planejar verificar (não comprova observação)')]:
            if campo in registro:
                partes.append('<dt>' + rotulo + '</dt><dd>' + _texto(registro[campo]) + '</dd>')
        for campo, rotulo in ROTULOS.items():
            partes.append('<dt>' + rotulo + '</dt><dd>' + _texto(registro.get(campo)) + '</dd>')
        partes.append('</dl><h3>Campos pendentes</h3><ul>')
        for campo in detalhe['campos_pendentes']:
            partes.append('<li>' + _texto(ROTULOS.get(campo, campo)) + '</li>')
        partes.append('</ul>')
        if not detalhe['campos_pendentes']:
            partes.append('<p>Campos preenchidos. Conferir a situação acima, fonte, validade, escopo e associação. Ainda sem aprovação operacional.</p>')
        partes.append('<h3>Anotações para revisão</h3><div class="anotacoes"></div></article>')
    partes.append('</main></body></html>')
    return '\n'.join(partes)
