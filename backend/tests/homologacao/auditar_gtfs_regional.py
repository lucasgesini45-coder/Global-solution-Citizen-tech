"""Auditoria regional offline. Nenhuma publicação no banco da aplicação."""
import argparse
import csv
from collections import Counter, defaultdict
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import hashlib
import io
import json
from pathlib import Path
import re
import tempfile
import unicodedata
from unittest.mock import patch
from zoneinfo import ZoneInfo
import zipfile

MUNICIPIOS=set("aruja|barueri|biritiba mirim|caieiras|cajamar|carapicuiba|cotia|diadema|embu das artes|embu guacu|ferraz de vasconcelos|francisco morato|franco da rocha|guararema|guarulhos|itapecerica da serra|itapevi|itaquaquecetuba|jandira|juquitiba|mairipora|maua|mogi das cruzes|osasco|pirapora do bom jesus|poa|ribeirao pires|rio grande da serra|salesopolis|santa isabel|santana de parnaiba|santo andre|sao bernardo do campo|sao caetano do sul|sao lourenco da serra|sao paulo|suzano|taboao da serra|vargem grande paulista".split("|"))
ALIASES={"embu":"embu das artes","sp":"sao paulo"}
FARES_V2={"fare_products.txt","fare_leg_rules.txt","fare_transfer_rules.txt","fare_media.txt","fare_leg_join_rules.txt","fare_rider_categories.txt"}
ARQUIVOS_SUPORTADOS={"agency.txt","routes.txt","trips.txt","stop_times.txt","stops.txt","calendar.txt","calendar_dates.txt","shapes.txt","frequencies.txt","fare_attributes.txt","fare_rules.txt","feed_info.txt"}
DATA=date(2026,12,7)
HASHES={"sptrans":"069da0a9baaadff5bc9ff1a1b427ffb275b800fcfcc284f1e5ddc3b970abb75d","artesp":"906ef1c88c4cdfdc5836ceb8c47b1236067009a7e8e73971d200e63191ae9bc9"}

def normalizar(x):
    return " ".join(unicodedata.normalize("NFKD",x).encode("ascii","ignore").decode().casefold().replace("-"," ").split())

def extremos(nome):
    # Separadores internos em parênteses não delimitam municípios.
    sem_parenteses=re.sub(r"\([^()]*\)","",nome)
    partes=re.split(r"\s+-\s+",sem_parenteses.strip())
    if len(partes)!=2:
        return None
    cidades=tuple(ALIASES.get(normalizar(x),normalizar(x)) for x in partes)
    return cidades if all(x in MUNICIPIOS for x in cidades) else None

def seleciona(r,sistema):
    if sistema=="emtu":
        return r.get("route_type")=="3" and extremos(r.get("route_long_name","")) is not None
    if sistema=="sptrans":
        return r.get("route_type")=="3"
    if sistema=="metroferroviario":
        # L7 chega a Jundiaí, fora da RMSP. Não afirmar situação operacional
        # das outras linhas só por constarem no feed.
        return r.get("route_type") in ("1","2") and r.get("route_id")!="CPTM L07"
    raise ValueError("Sistema inválido")

def linhas(z,n):
    with z.open(n) as f:
        yield from csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig",newline=""))

def copiar(z,saida,n,aceitar,observar=lambda r:None):
    if n not in z.namelist(): return 0
    cont=0
    with z.open(n) as f, saida.open(n,"w",force_zip64=True) as o:
        reader=csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig",newline=""))
        with io.TextIOWrapper(o,encoding="utf-8",newline="") as txt:
            writer=csv.DictWriter(txt,fieldnames=reader.fieldnames)
            writer.writeheader()
            for r in reader:
                if aceitar(r):
                    observar(r)
                    writer.writerow(r);cont+=1
    return cont

def recortar(dados,destino,sistema):
    with zipfile.ZipFile(io.BytesIO(dados)) as z:
        nomes=set(z.namelist())
        if len(nomes)!=len(z.namelist()) or sum(i.file_size for i in z.infolist())>2*1024**3:
            raise ValueError("ZIP inválido ou excessivo")
        if nomes-ARQUIVOS_SUPORTADOS:
            raise ValueError("Tabelas não tratadas no recorte: "+str(sorted(nomes-ARQUIVOS_SUPORTADOS)))
        rotas={r["route_id"]:r for r in linhas(z,"routes.txt") if seleciona(r,sistema)}
        viagens={r["trip_id"]:r for r in linhas(z,"trips.txt") if r["route_id"] in rotas}
        rotas_candidatas=set(rotas)
        total_viagens_candidatas=len(viagens)
        contagem_paradas=Counter(r["trip_id"] for r in linhas(z,"stop_times.txt") if r["trip_id"] in viagens)
        sem_horario={tid for tid in viagens if contagem_paradas[tid]==0}
        uma_parada={tid for tid in viagens if contagem_paradas[tid]==1}
        descartadas=sem_horario|uma_parada
        perdas_por_linha=Counter(viagens[tid]["route_id"] for tid in descartadas)
        viagens={tid:r for tid,r in viagens.items() if tid not in descartadas}
        rotas_com_viagem={r["route_id"] for r in viagens.values()}
        rotas_sem_viagem=rotas_candidatas-rotas_com_viagem
        rotas={rid:r for rid,r in rotas.items() if rid in rotas_com_viagem}
        servicos={r["service_id"] for r in viagens.values()}
        shapes={r.get("shape_id") for r in viagens.values()}-{None,""}
        agencies={r.get("agency_id") for r in rotas.values()}
        paradas=set()
        regras=[r for r in linhas(z,"fare_rules.txt") if r.get("route_id") in rotas] if "fare_rules.txt" in nomes else []
        fares={r["fare_id"] for r in regras}
        nfreq=Counter()
        with zipfile.ZipFile(destino,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=3) as out:
            cont={}
            def add(n,fn,obs=lambda r:None):
                if n in nomes: cont[n]=copiar(z,out,n,fn,obs)
            add("routes.txt",lambda r:r["route_id"] in rotas)
            add("trips.txt",lambda r:r["trip_id"] in viagens)
            add("stop_times.txt",lambda r:r["trip_id"] in viagens,lambda r:paradas.add(r["stop_id"]))
            add("stops.txt",lambda r:r["stop_id"] in paradas)
            add("agency.txt",lambda r:r.get("agency_id") in agencies or len(agencies)==1)
            for n in ("calendar.txt","calendar_dates.txt"):
                add(n,lambda r:r["service_id"] in servicos)
            add("shapes.txt",lambda r:r["shape_id"] in shapes)
            add("frequencies.txt",lambda r:r["trip_id"] in viagens,lambda r:nfreq.update([r.get("exact_times") or "ausente"]))
            add("fare_rules.txt",lambda r:r.get("route_id") in rotas)
            add("fare_attributes.txt",lambda r:r["fare_id"] in fares)
            add("feed_info.txt",lambda r:True)
        if cont.get("stops.txt")!=len(paradas) or not all(cont.get(n,0)>0 for n in ("routes.txt","trips.txt","stops.txt","stop_times.txt")):
            raise ValueError("Recorte incompleto ou referências de parada inválidas")
        return {"inventario":cont,"frequencias_exact_times":dict(nfreq),"sha256_recorte":hashlib.sha256(Path(destino).read_bytes()).hexdigest(),
                "rotas":sorted(rotas),"excluidas":len(list(linhas(z,"routes.txt")))-len(rotas),"fares_v2":sorted(nomes&FARES_V2),
                "qualidade_fonte":{"linhas_candidatas":len(rotas_candidatas),"viagens_candidatas":total_viagens_candidatas,
                    "viagens_sem_stop_times":len(sem_horario),"viagens_com_uma_parada":len(uma_parada),
                    "viagens_descartadas_por_linha":dict(sorted(perdas_por_linha.items())),
                    "linhas_sem_viagem_importavel":sorted(rotas_sem_viagem),"linhas_importaveis":len(rotas)},
                "criterio":"extremos declarados na RMSP" if sistema=="emtu" else "modal GTFS e exclusão L7 no ferroviário"}

def comparar_tarifas(dados,catalogo,integracoes):
    with zipfile.ZipFile(io.BytesIO(dados)) as z:
        rotas={r["route_id"]:r for r in linhas(z,"routes.txt") if seleciona(r,"emtu")}
        valores=defaultdict(set)
        for r in linhas(z,"fare_attributes.txt"):
            try:
                v=Decimal(r["price"])*100
                if r.get("currency_type")=="BRL" and v.is_finite() and v>=0 and v==v.to_integral_value():
                    valores[r["fare_id"]].add(int(v))
            except (KeyError,ValueError,InvalidOperation): pass
        por_rota=defaultdict(set)
        for r in linhas(z,"fare_rules.txt"):
            if r.get("route_id") in rotas:
                por_rota[r["route_id"]].update(valores[r["fare_id"]])
        rel=[]
        for rid,r in sorted(rotas.items()):
            c=catalogo.get(rid); vs=sorted(por_rota[rid])
            status="sem_candidato" if not vs else "candidato_nao_auditado" if not c else "valor_integral_igual" if vs==[c["centavos"]] else "divergencia"
            rel.append({"linha":rid,"denominacao":r["route_long_name"],"municipios_extremos":extremos(r["route_long_name"]),
                        "candidatos_centavos":vs,"catalogo_centavos":c["centavos"] if c else None,
                        "integracao_no_catalogo":rid in integracoes,"status":status})
        return {"contagens":dict(Counter(x["status"] for x in rel)),"linhas":rel,
                "catalogo_fora_recorte":sorted(set(catalogo)-set(rotas)),
                "integracoes_no_recorte":len(set(integracoes)&set(rotas)),
                "aviso":"Valores GTFS são referências candidatas, não totais de viagem, seções ou benefícios confirmados."}

def ler_fontes(pasta):
    resumo=json.loads((pasta/"resumo.json").read_text(encoding="utf-8"))["fontes"]
    fontes={}
    for n,hash_esperado in HASHES.items():
        meta=json.loads((pasta/(n+".json")).read_text(encoding="utf-8"))
        if resumo[n]["status"]!="coletado" or meta.get("status")!="coletado" or meta.get("sha256")!=hash_esperado or resumo[n].get("sha256")!=hash_esperado:
            raise ValueError("Metadados de aquisição inconsistentes: "+n)
        url=meta.get("url")
        if not isinstance(url,str) or not url.startswith("https://"):
            raise ValueError("URL de origem ausente ou inválida: "+n)
        fontes[n]=meta
    return fontes

def executar(pasta,saida):
    from backend.src.transporte.importar_gtfs import importar_gtfs
    from backend.src.transporte.cobertura import consultar_cobertura
    from backend.src.rotas.tarifas_artesp import catalogo
    from backend.src.rotas.integracoes_artesp import catalogo_integracoes
    fontes=ler_fontes(pasta)
    dados={n:(pasta/(n+".zip")).read_bytes() for n in HASHES}
    for n,v in dados.items():
        if hashlib.sha256(v).hexdigest()!=HASHES[n]:
            raise ValueError("Fonte mudou desde aquisição auditada: "+n)
    rel={"escopo":"auditoria isolada, sem publicação","data_referencia":DATA.isoformat(),"hashes_originais":HASHES,
         "tarifas_artesp":comparar_tarifas(dados["artesp"],catalogo()["linhas"],catalogo_integracoes()["linhas"]),
         "importacoes":{}}
    with tempfile.TemporaryDirectory(prefix="citizen-auditoria-gtfs-") as d:
        raiz=Path(d);(raiz/"docs").mkdir()
        banco=raiz/"auditoria.sqlite"
        for sistema,fonte in (("sptrans","sptrans"),("metroferroviario","sptrans"),("emtu","artesp")):
            item={}
            try:
                arquivo=raiz/(sistema+".zip")
                item["recorte"]=recortar(dados[fonte],arquivo,sistema)
                # Banco isolado obrigatório, data de auditoria fixa. Não mudar
                # regras de produção para aceitar erros de fonte.
                with patch("backend.src.transporte.importar_gtfs.RAIZ_REPOSITORIO",raiz):
                    item["resultado"]=importar_gtfs(sistema,arquivo,fontes[fonte]["url"],origem_dados="real",
                        caminho_banco=banco,hoje=datetime(2026,12,7,tzinfo=ZoneInfo("America/Sao_Paulo")),proteger_atualizacao=True)
                    repeticao=importar_gtfs(sistema,arquivo,fontes[fonte]["url"],origem_dados="real",caminho_banco=banco,proteger_atualizacao=True)
                assert repeticao["status"]=="ja_importado",repeticao
                item["idempotencia"]=repeticao["status"]
                assert item["resultado"]["n_linhas"]==item["recorte"]["qualidade_fonte"]["linhas_importaveis"]
                item["status"]="sucesso"
                item["cobertura_recorte"]="parcial" if item["recorte"]["qualidade_fonte"]["linhas_sem_viagem_importavel"] or item["recorte"]["qualidade_fonte"]["viagens_descartadas_por_linha"] else "sem_perdas_identificadas"
            except Exception as e:
                item.update(status="falha",erro=f"{type(e).__name__}: {e}")
            rel["importacoes"][sistema]=item
        rel["cobertura"]=[consultar_cobertura(banco,dia=d,hoje=DATA) for d in (DATA,date(2026,12,12))]
        rel["cobertura_geografica_integral_confirmada"]=False
        rel["aviso_cobertura"]="Diagnóstico SQLite disponível significa que há serviço programado importado, não que todas as linhas da região estejam cobertas. Ver qualidade_fonte por sistema."
        rel["aviso_frequencia"]="Expansão de frequencies sem exact_times=1 no importador legado é aproximação, não horário fixo. Banco descartado; não publicar estes dados como grade exata."
    saida.parent.mkdir(parents=True,exist_ok=True)
    saida.write_text(json.dumps(rel,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"tarifas":rel["tarifas_artesp"]["contagens"],"importacoes":{k:{x:v for x,v in i.items() if x!="recorte"} | {"qualidade_fonte":i.get("recorte",{}).get("qualidade_fonte")} for k,i in rel["importacoes"].items()}},ensure_ascii=False,indent=2),flush=True)
    return all(i["status"]=="sucesso" for i in rel["importacoes"].values())

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--pasta",default="evidencias-aquisicao-gtfs",type=Path);p.add_argument("--saida",default="evidencias-aquisicao-gtfs/auditoria-regional.json",type=Path);a=p.parse_args()
    raise SystemExit(0 if executar(a.pasta,a.saida) else 1)
