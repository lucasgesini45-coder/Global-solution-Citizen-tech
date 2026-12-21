"""Estimativas com um acesso aos trilhos; transferências de área paga limitadas ao catálogo."""
import json
import re
import unicodedata
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

MODOS = {'SUBWAY', 'SUBURBAN', 'REGIONAL_RAIL', 'RAIL', 'METRO', 'TRAM'}
FUSO = ZoneInfo('America/Sao_Paulo')


def normalizar(texto):
    return ''.join(c for c in unicodedata.normalize('NFKD', str(texto or '').upper()) if not unicodedata.combining(c)).strip()


def transferencia_catalogada(anterior, atual, regras):
    """Reconhece a ligação entre IDs distintos, sem liberar por nome apenas.

    Exige uma caminhada explícita entre as duas paradas catalogadas,
    em ordem cronológica e dentro do horário de transferência conferido.
    """
    a, b = anterior['leg']['to'], atual['leg']['from']
    caminhos = atual['caminhos']
    if len(caminhos) != 1:
        return False
    w = caminhos[0]
    try:
        inicio = datetime.fromisoformat(w['startTime'].replace('Z', '+00:00'))
        fim = datetime.fromisoformat(w['endTime'].replace('Z', '+00:00'))
        if inicio.utcoffset() is None or fim.utcoffset() is None:
            return False
        inicio, fim = inicio.astimezone(FUSO), fim.astimezone(FUSO)
        if not anterior['fim'] <= inicio < fim <= atual['inicio']:
            return False
        if not anterior['fim'].date() == inicio.date() == fim.date() == atual['inicio'].date():
            return False
        if w['from']['stopId'] != a['stopId'] or w['to']['stopId'] != b['stopId']:
            return False
        pontos = {(anterior['numero'], a['stopId']), (atual['numero'], b['stopId'])}
        for regra in regras.get('transferencias_entre_paradas', []):
            esperados = {(p['linha'], p['stop_id']) for p in regra['pontos']}
            nomes = [normalizar(p.get('name')) for p in (a, b, w['from'], w['to'])]
            if pontos != esperados or any(n != regra['estacao'] for n in nomes):
                continue
            # O embarque seguinte deve ocorrer antes do fechamento. Não se
            # presume a hora da catraca se o itinerário atravessa meia-noite.
            return all(regra['inicio_minuto'] <= t.hour * 60 + t.minute
                       < regra['fim_minuto_exclusivo']
                       for t in (inicio, fim, atual['inicio']))
    except (KeyError, TypeError, ValueError, AttributeError):
        return False
    return False


def estimar_trilhos(viagem, onibus, hoje):
    regras = json.loads((Path(__file__).resolve().parents[1] / 'data/tarifas_trilhos.json').read_text())
    r = dict(status='indisponivel', cenarios=[], fonte=regras['fontes'][0], fontes=regras['fontes'],
             rotulo_fonte='Metrô e SPTrans', versao=regras['versao'], consultada_em=regras['consultada_em'],
             aviso='Não foi possível identificar todas as tarifas deste trajeto.')
    if not date.fromisoformat(regras['consultada_em']) <= hoje <= date.fromisoformat(regras['revisar_apos']):
        r['aviso'] = 'A tabela de metrô e trem precisa de nova conferência.'
        return r
    pagos, caminhos, ids = [], [], set()
    for leg in viagem['legs']:
        if leg.get('mode') == 'WALK':
            caminhos.append(leg)
            continue
        try:
            if str(leg.get('agencyName', '')).upper() != 'SPTRANS' or urlsplit(leg.get('agencyUrl') or '').hostname not in {'sptrans.com.br', 'www.sptrans.com.br'}:
                return r
            inicio = datetime.fromisoformat(leg['startTime'].replace('Z','+00:00'))
            fim = datetime.fromisoformat(leg['endTime'].replace('Z','+00:00'))
            if inicio.utcoffset() is None or fim.utcoffset() is None or fim <= inicio:
                return r
            inicio, fim = inicio.astimezone(FUSO), fim.astimezone(FUSO)
            if not date.fromisoformat(regras['vigencia_inicio']) <= inicio.date() <= date.fromisoformat(regras['revisar_apos']):
                return r
            if pagos and inicio < pagos[-1]['fim']:
                return r
            linha, trip = leg.get('routeId'), leg.get('tripId')
            if not isinstance(linha,str) or not linha or not isinstance(trip,str) or not trip or trip in ids:
                return r
            ids.add(trip)
            numero = None
            if leg.get('mode') in MODOS:
                # SPTrans é o publicador do GTFS integrado, não a operadora dos trens.
                match = re.fullmatch(r'BR-SAO-PAULO_(METRO|CPTM) L(\d+)', normalizar(linha))
                if not match: return r
                numero = int(match[2])
                if numero not in ({1,2,3,4,5,15} if match[1]=='METRO' else {7,8,9,10,11,12,13}):
                    return r
            elif leg.get('mode') != 'BUS':
                return r
            pagos.append(dict(leg=leg,inicio=inicio,fim=fim,numero=numero,caminhos=caminhos))
            caminhos = []
        except (ValueError,TypeError,KeyError,AttributeError):
            return r
    trilhos = [p for p in pagos if p['numero'] is not None]
    if not trilhos: return r
    # Não cobrar por linha nem presumir que uma caminhada é transferência gratuita.
    for anterior, atual in zip(trilhos, trilhos[1:]):
        a, b = anterior['leg'].get('to',{}), atual['leg'].get('from',{})
        if not isinstance(a, dict) or not isinstance(b, dict): return r
        nome = normalizar(a.get('name'))
        par = regras['transferencias'].get(nome, [])
        estacao = a.get('stopId')
        caminhada_interna = all(isinstance(w.get('from'),dict) and isinstance(w.get('to'),dict) and w['from'].get('stopId') == estacao == w['to'].get('stopId') for w in atual['caminhos'])
        consecutivos = pagos.index(atual) == pagos.index(anterior)+1
        mesma_parada = (estacao and estacao == b.get('stopId') and nome == normalizar(b.get('name'))
                        and set(par) == {anterior['numero'], atual['numero']} and caminhada_interna
                        and anterior['inicio'].date() == atual['inicio'].date()
                        and atual['inicio'].hour * 60 + atual['inicio'].minute >= 280)
        if not (consecutivos and (mesma_parada or transferencia_catalogada(anterior, atual, regras))):
            r['aviso']='A transferência entre linhas ou a reentrada nos trilhos precisa de conferência tarifária.'
            return r
    buses = [p for p in pagos if p['numero'] is None]
    def gratuito(p):
        return p['inicio'].weekday()==6 or p['inicio'].strftime('%m-%d') in onibus['dias_gratuitos']
    avulso = regras['centavos_unitario'] + sum(0 if gratuito(p) else onibus['centavos_onibus'] for p in buses)
    cenarios = [{'pagamento':'QR Code nos trilhos + dinheiro no ônibus' if buses else 'QR Code unitário', 'centavos':avulso}]
    entrada = trilhos[0]['inicio']
    primeira = pagos[0]['inicio']
    janela = all((p['inicio']-primeira).total_seconds() <= onibus['janela_segundos'] for p in buses)
    linhas = [p['leg']['routeId'] for p in buses]
    # Na faixa potencial de Madrugador, manter apenas QR Code; a hora da catraca não é fornecida.
    minuto = entrada.hour*60+entrada.minute
    madrugador = 240 <= minuto <= 375
    mesma_gratuidade = len({gratuito(p) for p in buses}) <= 1
    comum = None
    if not madrugador and mesma_gratuidade:
        if not buses or all(gratuito(p) for p in buses):
            comum = regras['centavos_unitario']
        elif len(buses)<=3 and len(set(linhas))==len(linhas) and janela and (entrada-primeira).total_seconds()<=7200:
            comum = regras['centavos_integrado']
    if comum is not None:
        cenarios.insert(0, {'pagamento':'Bilhete Único comum','centavos':comum})
    aviso = ('Estimativa para uma entrada nos trilhos, permanecendo na área paga nas transferências identificadas. '
             'Bilhete Único com crédito comum e sem viagem anterior na integração. Não inclui vale-transporte, estudante ou benefícios pessoais. ')
    if comum is None:
        aviso += 'Bilhete Único não estimado: conferir horários, Madrugador, quantidade de embarques e regras de integração. '
    aviso += 'QR Code não integra com ônibus; dinheiro considera cada embarque municipal pago. Confira a tarifa antes de sair.'
    r.update(status='estimativa',cenarios=cenarios,aviso=aviso)
    return r
