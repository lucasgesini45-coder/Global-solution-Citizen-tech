"""Planeja coleta a partir de uma exportação; nunca transforma trajeto em evidência."""
from copy import deepcopy
import json

from backend.src.coleta_acessibilidade import criar_modelo_coleta
from backend.src.geografia import validar_coordenadas

TRANSPORTE = {'BUS', 'SUBWAY', 'SUBURBAN', 'REGIONAL_RAIL', 'RAIL', 'METRO', 'TRAM', 'FERRY'}


def _selecao(documento):
    contexto = documento.get('contexto_selecao')
    if contexto is None:
        return None
    if not isinstance(contexto, dict):
        raise ValueError('contexto_selecao deve ser um objeto.')
    for campo in ('origem', 'destino'):
        ponto = contexto.get(campo)
        if ponto is None:
            continue
        if not isinstance(ponto, dict) or not isinstance(ponto.get('nome'), str) or not ponto['nome'].strip():
            raise ValueError(f'{campo}: nome selecionado inválido.')
        validar_coordenadas(ponto.get('lat'), ponto.get('lon'))
        acesso = ponto.get('acesso_documentado')
        if acesso is not None and not isinstance(acesso, dict):
            raise ValueError(f'{campo}: acesso documentado inválido.')
    return deepcopy(contexto)


def _stop(trecho, extremo):
    meta = trecho.get('metadados_provedor') if isinstance(trecho, dict) else None
    lugar = meta.get(extremo) if isinstance(meta, dict) else None
    valor = lugar.get('stopId') if isinstance(lugar, dict) else None
    return valor if isinstance(valor, str) and valor.strip() else None


def _transferencia(trechos, indice, geometria):
    if not 0 < indice < len(trechos) - 1 or len(set(tuple(p) for p in geometria)) > 1:
        return False
    atual, antes, depois = trechos[indice], trechos[indice-1], trechos[indice+1]
    if not all(isinstance(t, dict) and str(t.get('modal', '')).upper() in TRANSPORTE for t in (antes, depois)):
        return False
    parada = _stop(atual, 'from')
    return bool(parada and parada == _stop(atual, 'to') == _stop(antes, 'to') == _stop(depois, 'from'))


def criar_coleta_do_trajeto(documento):
    if not isinstance(documento, dict) or documento.get('versao_esquema') != '1.0' or documento.get('tipo_documento') != 'TRAJETO_PARA_AVALIACAO':
        raise ValueError('Esperado um trajeto exportado para avaliação, versão 1.0.')
    if documento.get('uso_operacional_autorizado') is not False:
        raise ValueError('A exportação deve declarar uso_operacional_autorizado: false.')
    if documento.get('ordem_coordenadas') != ['latitude', 'longitude']:
        raise ValueError('A ordem de coordenadas deve ser latitude, longitude.')
    alternativa = documento.get('alternativa_selecionada')
    if type(alternativa) is not int or alternativa < 1:
        raise ValueError('Alternativa selecionada inválida.')
    try:
        json.dumps(documento, allow_nan=False)
    except (ValueError, TypeError) as erro:
        raise ValueError('A exportação contém valores JSON inválidos ou não finitos.') from erro
    rota = documento.get('rota')
    if not isinstance(rota, dict):
        raise ValueError('rota deve ser um objeto.')
    trechos = rota.get('trechos')
    if not isinstance(trechos, list) or not 1 <= len(trechos) <= 200:
        raise ValueError('O trajeto deve conter de 1 a 200 etapas.')
    quantidade = rota.get('quantidade_etapas_provedor')
    omitidas = rota.get('quantidade_etapas_sem_geometria')
    for nome, valor in [('quantidade_etapas_provedor', quantidade), ('quantidade_etapas_sem_geometria', omitidas)]:
        if valor is not None and (type(valor) is not int or valor < 0):
            raise ValueError(f'{nome} deve ser inteiro não negativo.')
    if quantidade is not None and quantidade < len(trechos):
        raise ValueError('Quantidade do provedor menor que as etapas exportadas.')
    if quantidade is not None and omitidas is not None and quantidade != len(trechos) + omitidas:
        raise ValueError('Contagens de etapas da exportação são inconsistentes.')

    coleta = criar_modelo_coleta()
    coleta['registros'] = []
    coleta['uso_operacional_autorizado'] = False
    coleta['contexto_trajeto'] = {
        'selecao_usuario': _selecao(documento),
        'alternativa_selecionada': alternativa,
        'exportado_em': documento.get('exportado_em'),
        'resposta_recebida_em': documento.get('resposta_recebida_em'),
        'fonte_planejamento': rota.get('fonte'),
        'ordem_coordenadas': ['latitude', 'longitude'],
        'quantidade_etapas_provedor': quantidade,
        'quantidade_etapas_sem_geometria': omitidas,
        'aviso_provedor': rota.get('aviso'),
        'metadados_provedor': deepcopy(rota.get('metadados_provedor')),
        'etapas': [],
    }
    pendencias = ['As associações entre etapas e registros de acessibilidade ainda precisam de revisão.']
    selecao = coleta['contexto_trajeto']['selecao_usuario'] or {}
    for extremo in ('origem', 'destino'):
        if not selecao.get(extremo):
            pendencias.append(f'Nome e acesso de {extremo} não preservados nesta exportação; conferir no aplicativo, sem inferir a porta pelas coordenadas.')
    if omitidas or (quantidade is not None and quantidade > len(trechos)):
        pendencias.append('O trajeto está parcial: há etapas do provedor não exportadas. A coleta não cobre esses segmentos.')
    if quantidade is None or omitidas is None:
        pendencias.append('A exportação não informa todas as contagens necessárias para conferir a completude do trajeto.')

    for posicao, trecho in enumerate(trechos, 1):
        if not isinstance(trecho, dict):
            raise ValueError(f'Etapa {posicao}: deve ser um objeto.')
        for campo in ('modal', 'de', 'para'):
            if not isinstance(trecho.get(campo), str) or not trecho[campo].strip():
                raise ValueError(f'Etapa {posicao}: {campo} deve ser informado.')
        geometria = trecho.get('trajeto', [])
        if not isinstance(geometria, list) or len(geometria) > 20000:
            raise ValueError(f'Etapa {posicao}: geometria inválida ou excessiva.')
        for ponto in geometria:
            if not isinstance(ponto, (list, tuple)) or len(ponto) != 2:
                raise ValueError(f'Etapa {posicao}: ponto inválido.')
            validar_coordenadas(*ponto)
        metadados = trecho.get('metadados_provedor')
        if metadados is not None and not isinstance(metadados, dict):
            raise ValueError(f'Etapa {posicao}: metadados devem ser um objeto.')
        referencia = f'T{posicao}'
        coleta['contexto_trajeto']['etapas'].append({
            'referencia_etapa_local': referencia, 'dados_exportados': deepcopy(trecho)})
        modo = trecho['modal'].upper()
        if modo == 'WALK':
            tarefas = [('CAMINHADA', 'Conferir calçadas, travessias, desníveis e acessos ao longo do caminho exportado.')]
            if _transferencia(trechos, posicao-1, geometria):
                tarefas = [('TRANSFERENCIA_A_CONFERIR', 'Conferir a ligação física entre desembarque e novo embarque. O provedor usa a mesma parada sem detalhar o caminho; isso não comprova ausência de degraus ou deslocamento.')]
                pendencias.append(f'{referencia}: transferência a conferir, na mesma parada do provedor e sem caminho detalhado. Não confirma passagem sem degraus.')
            elif len(set(tuple(p) for p in geometria)) < 2:
                pendencias.append(f'{referencia}: caminhada sem geometria entre pontos distintos; delimitar o percurso antes da coleta.')
        elif modo in TRANSPORTE:
            tarefas = [
                ('EMBARQUE', 'Conferir acesso à parada/plataforma e embarque no veículo da viagem indicada.'),
                ('VIAGEM', 'Conferir as condições relevantes dentro do veículo; infraestrutura fixa não comprova a condição desta viagem.'),
                ('DESEMBARQUE', 'Conferir desembarque e saída da parada/plataforma até o próximo segmento.'),
            ]
            meta = metadados or {}
            campos = [k for k in ('agencyName', 'routeId', 'tripId') if not isinstance(meta.get(k), str) or not meta[k].strip()]
            for extremo in ('from', 'to'):
                lugar = meta.get(extremo)
                if not isinstance(lugar, dict) or not isinstance(lugar.get('stopId'), str) or not lugar['stopId'].strip():
                    campos.append(extremo + '.stopId')
            if campos:
                pendencias.append(f'{referencia}: faltam identificadores do provedor: ' + ', '.join(campos) + '.')
        else:
            tarefas = [('REVISAO_ETAPA', 'Classificar o modo de transporte e definir o escopo da coleta antes de observar condições.')]
            pendencias.append(f'{referencia}: modal {modo} ainda não possui roteiro específico.')
        for categoria, escopo in tarefas:
            registro = criar_modelo_coleta()['registros'][0]
            de, para = trecho['de'].strip(), trecho['para'].strip()
            if posicao == 1 and de.upper() == 'START':
                de = (selecao.get('origem') or {}).get('nome') or 'Origem não identificada (START)'
            if posicao == len(trechos) and para.upper() == 'END':
                para = (selecao.get('destino') or {}).get('nome') or 'Destino não identificado (END)'
            registro.update(referencia_etapa_local=referencia, categoria_planejamento=categoria,
                            descricao_local=f"{de} → {para} ({categoria.lower()})",
                            escopo_planejado=escopo)
            # ID de etapa não é ID estável do trecho, nem identificador de evidência.
            # Datas da viagem/exportação não preenchem observação ou validade.
            coleta['registros'].append(registro)
    coleta['pendencias_planejamento'] = pendencias
    coleta['limitacoes'] = [
        'Referências T1, T2 etc. valem somente para esta exportação; não são associações aprovadas.',
        'Geometria e metadados são planejamento, não comprovação de passagem sem degraus.',
        'Endereços e acessos selecionados são contexto da consulta; não confirmam a porta nem condições físicas.',
        'Dividir registros quando fonte, sentido, validade ou condição física forem distintos.',
        'Não avalia acessibilidade universal nem segurança criminal e não libera rotas reais.',
    ]
    return coleta
