"""Auditoria offline de H08; não altera as respostas do roteador."""
import argparse
import csv
from collections import defaultdict
from datetime import datetime, time
import hashlib
import io
import json
from pathlib import Path
from zoneinfo import ZoneInfo
import zipfile

SP = ZoneInfo('America/Sao_Paulo')
PREFIXOS = {'artesp': 'br-ARTESP_', 'sptrans': 'br-sao-paulo_'}
DIAS = ('monday','tuesday','wednesday','thursday','friday','saturday','sunday')

def segundos(valor):
    h,m,s=map(int,valor.split(':'))
    if h<0 or not 0<=m<60 or not 0<=s<60:
        raise ValueError('Hora GTFS inválida')
    return h*3600+m*60+s

def local(valor,dia):
    d=datetime.fromisoformat(valor.replace('Z','+00:00'))
    if d.tzinfo is None:
        raise ValueError('Horário sem fuso')
    return int((d.astimezone(SP)-datetime.combine(dia,time(),SP)).total_seconds())

def sem_prefixo(valor,fonte):
    if not valor.startswith(PREFIXOS[fonte]):
        raise ValueError('ID fora do feed esperado')
    return valor[len(PREFIXOS[fonte]):]

def linhas(z,nome):
    with z.open(nome) as f:
        yield from csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig'))

def carregar(dados,codigos,dia):
    with zipfile.ZipFile(io.BytesIO(dados)) as z:
        data=dia.strftime('%Y%m%d')
        ativos={r['service_id'] for r in linhas(z,'calendar.txt') if r['start_date']<=data<=r['end_date'] and r[DIAS[dia.weekday()]]=='1'}
        if 'calendar_dates.txt' in z.namelist():
            for r in linhas(z,'calendar_dates.txt'):
                if r['date']==data:
                    if r['exception_type']=='1': ativos.add(r['service_id'])
                    elif r['exception_type']=='2': ativos.discard(r['service_id'])
        trips={r['trip_id']:r for r in linhas(z,'trips.txt') if r['route_id'] in codigos and r['service_id'] in ativos}
        stops=defaultdict(list)
        for r in linhas(z,'stop_times.txt'):
            if r['trip_id'] in trips: stops[r['trip_id']].append(r)
        for v in stops.values(): v.sort(key=lambda r:int(r['stop_sequence']))
        freq=defaultdict(list)
        if 'frequencies.txt' in z.namelist():
            for r in linhas(z,'frequencies.txt'):
                if r['trip_id'] in trips: freq[r['trip_id']].append(r)
    return trips,stops,freq

def candidatos(leg,fonte,feed):
    trips,stops,freq=feed
    ids=[sem_prefixo(p['stopId'],fonte) for p in [leg['from'],*leg.get('intermediateStops',[]),leg['to']]]
    rota=sem_prefixo(leg['routeId'],fonte)
    for tid,t in trips.items():
        if t['route_id']!=rota or t['direction_id']!=str(leg['directionId']): continue
        p=stops[tid]; seq=[x['stop_id'] for x in p]
        for j in range(len(seq)-len(ids)+1):
            if seq[j:j+len(ids)]!=ids: continue
            k=j+len(ids)-1
            yield {'trip_id':tid,'service_id':t['service_id'],'direction_id':t['direction_id'],'headsign':t['trip_headsign'],'paradas':ids,'inicio':segundos(p[0]['departure_time']),'embarque':segundos(p[j]['departure_time']),'desembarque':segundos(p[k]['arrival_time']),'frequencias':freq[tid]}

def avaliar(a,b,artesp,sptrans,caminhada,dia,limite=60):
    inicio=local(a['tripFrom']['departure'],dia)
    embarque,desembarque=local(a['startTime'],dia),local(a['endTime'],dia)
    candidatos_a=list(candidatos(a,'artesp',artesp)); candidatos_b=list(candidatos(b,'sptrans',sptrans))
    if not candidatos_a or not candidatos_b: return {'status':'sem_correspondencia'}
    # A identidade da partida no ponto inicial tem prioridade sobre proximidade.
    ca=min(candidatos_a,key=lambda c:(c['inicio']!=inicio,max(abs(c['embarque']-embarque),abs(c['desembarque']-desembarque)),c['trip_id']))
    delta=[ca['embarque']-embarque,ca['desembarque']-desembarque]
    chegada=ca['desembarque']+caminhada
    previsto=local(b['startTime'],dia)
    cb=candidatos_b[0]; offset=cb['embarque']-cb['inicio']
    janelas=[{'inicio_parada':segundos(f['start_time'])+offset,'fim_parada':segundos(f['end_time'])+offset,'intervalo_seg':int(f['headway_secs']),'exact_times':f.get('exact_times') or '0'} for f in cb['frequencias']]
    janela=next((j for j in janelas if j['inicio_parada']<=previsto<j['fim_parada']),None)
    margem=previsto-chegada
    status=('conexao_incompativel' if margem<0 else 'partida_artesp_divergente' if ca['inicio']!=inicio or max(map(abs,delta))>limite else 'janela_nao_confirmada' if not janela else 'compativel_condicionada')
    return {'status':status,'artesp':ca,'sptrans':cb,'partida_origem_app':inicio,'delta_artesp_seg':delta,'caminhada_transferencia_seg':caminhada,'pronto_para_embarque_seg':chegada,'embarque_municipal_app_seg':previsto,'margem_seg':margem,'janela_municipal':janela,'horario_municipal_exato_confirmado':False}

def executar(aquisicao,homologacao):
    with zipfile.ZipFile(homologacao) as z: h=json.loads(z.read('H08.json'))
    dia=datetime.fromisoformat(h['partida_solicitada']).astimezone(SP).date()
    brutos=[v for resp in h['respostas_provedor'] for v in resp['dados'].get('itineraries',[])]
    def assinatura(etapas,bruto=False):
        return [(e['mode' if bruto else 'modal'],local(e['startTime' if bruto else 'embarque'],dia),local(e['endTime' if bruto else 'desembarque'],dia),e.get('routeId' if bruto else 'route_id')) for e in etapas]
    casos=[]
    for i,r in enumerate(h['resposta_app']['alternativas'],1):
        if sum(e['modal']=='BUS' for e in r['etapas'])!=2: continue
        correspondencias=[v for v in brutos if assinatura(v['legs'],True)==assinatura(r['etapas'])]
        if not correspondencias:
            raise ValueError(f'Alternativa {i} sem resposta bruta correspondente')
        v=correspondencias[0]
        indices=[j for j,e in enumerate(v['legs']) if e['mode']=='BUS']; x,y=indices
        a,b=v['legs'][x],v['legs'][y]
        if not a['routeId'].startswith(PREFIXOS['artesp']) or not b['routeId'].startswith(PREFIXOS['sptrans']): continue
        caminhada=sum(e['duration'] for e in v['legs'][x+1:y] if e['mode']=='WALK')
        casos.append((i,r,a,b,caminhada))
    with zipfile.ZipFile(aquisicao) as z:
        dados={n:z.read(n+'.zip') for n in PREFIXOS}
    feeds={n:carregar(dados[n],{sem_prefixo(c[idx]['routeId'],n) for c in casos},dia) for n,idx in [('artesp',2),('sptrans',3)]}
    res=[]
    for i,r,a,b,caminhada in casos:
        res.append({'alternativa':i,'linhas':[a['routeShortName'],b['routeShortName']],'partida_app':r['partida'],'chegada_app':r['chegada'],'tarifa':r['tarifa'],**avaliar(a,b,feeds['artesp'],feeds['sptrans'],caminhada,dia)})
    return {'id':'H08','data_servico':dia.isoformat(),'hashes_gtfs':{k:hashlib.sha256(v).hexdigest() for k,v in dados.items()},'tolerancia_auditoria_seg':60,'alternativas':res,'selecionadas_condicionadas':[r['alternativa'] for r in res if r['status']=='compativel_condicionada'],'aviso':'Não confirma passagem efetiva, caminhada independente ou débito. Frequência não equivale a horário fixo.'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('aquisicao');p.add_argument('homologacao');p.add_argument('--saida',default='revisao-h08.json');a=p.parse_args()
    resultado=executar(a.aquisicao,a.homologacao)
    Path(a.saida).write_text(json.dumps(resultado,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'selecionadas_condicionadas':resultado['selecionadas_condicionadas'],'status':[(r['alternativa'],r['status']) for r in resultado['alternativas']]},ensure_ascii=False))
