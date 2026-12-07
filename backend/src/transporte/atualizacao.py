"""Coleta oficial e validação conservadora. Nenhuma alteração tarifária sem revisão."""
import argparse
import csv
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import hashlib
from html.parser import HTMLParser
import io
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import urlparse
from urllib.request import Request, urlopen, HTTPRedirectHandler, build_opener
import zipfile
from zoneinfo import ZoneInfo

SP = ZoneInfo("America/Sao_Paulo")
CKAN = "https://dadosabertos.artesp.sp.gov.br/api/3/action/package_show?id=gtfs"
SPTRANS = "https://www.sptrans.com.br/tarifas"
HOSTS = {"dadosabertos.artesp.sp.gov.br","www.artesp.sp.gov.br","artesp.sp.gov.br",
         "www.sptrans.com.br","sptrans.com.br","www.emtu.sp.gov.br","emtu.sp.gov.br",
         "www.metro.sp.gov.br","metro.sp.gov.br","www.cptm.sp.gov.br","cptm.sp.gov.br"}
MAX_ZIP = 150 * 1024**2
MAX_UNCOMPRESSED = 2 * 1024**3

def validar_url(url):
    u = urlparse(url)
    if u.scheme != "https" or u.hostname not in HOSTS or u.username or u.password or u.port not in (None,443):
        raise ValueError("URL fora das fontes oficiais HTTPS.")
    return url

class RedirecionamentoOficial(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validar_url(newurl)
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def baixar(url, limite):
    validar_url(url)
    opener = build_opener(RedirecionamentoOficial())
    with opener.open(Request(url,headers={"User-Agent":"CitizenTechFIAP/0.4 (academic transport data validation)"}),timeout=45) as resposta:
        validar_url(resposta.geturl())
        dados = resposta.read(limite+1)
    if len(dados)>limite:
        raise ValueError("Fonte excede limite de tamanho.")
    return dados

def recurso_artesp(payload):
    if payload.get("success") is not True:
        raise ValueError("CKAN não confirmou a consulta.")
    recursos = []
    for r in payload["result"]["resources"]:
        if str(r.get("format","")).lower() != "zip" or r.get("state","active") != "active":
            continue
        d = r.get("last_modified") or r.get("metadata_modified") or r.get("created")
        if not d:
            continue
        try:
            data = datetime.fromisoformat(d.replace("Z","+00:00")).date()
        except ValueError:
            continue
        if data > datetime.now(SP).date():
            continue
        validar_url(r["url"])
        recursos.append((data,r["id"],r["url"]))
    if not recursos:
        raise ValueError("Sem recurso ZIP oficial datado.")
    d,ident,url=max(recursos)
    return {"id":ident,"data_fonte":d.isoformat(),"url":url}

def ler_csv(z,nome):
    with z.open(nome) as f:
        yield from csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig",newline=""))

def inspecionar_gtfs(dados):
    with zipfile.ZipFile(io.BytesIO(dados)) as z:
        nomes=z.namelist()
        if len(nomes)!=len(set(nomes)) or sum(i.file_size for i in z.infolist())>MAX_UNCOMPRESSED:
            raise ValueError("ZIP duplicado ou excessivo.")
        obrigatorios={"agency.txt","stops.txt","routes.txt","trips.txt","stop_times.txt"}
        if not obrigatorios<=set(nomes) or not {"calendar.txt","calendar_dates.txt"}&set(nomes):
            raise ValueError("GTFS incompleto.")
        inventario={n:sum(1 for _ in ler_csv(z,n)) for n in sorted(obrigatorios)}
        if not all(inventario.values()):
            raise ValueError("GTFS com tabela obrigatória vazia.")
        info=next(ler_csv(z,"feed_info.txt"),{}) if "feed_info.txt" in nomes else {}
        # Tarifas do GTFS são candidatas; não comprovam seção, cartão,
        # região ou integração. Preservar IDs brutos para revisão.
        tarifas=[]
        if {"fare_attributes.txt","fare_rules.txt"}<=set(nomes):
            valores={}
            for r in ler_csv(z,"fare_attributes.txt"):
                try:
                    v=Decimal(r["price"])*100
                    if not v.is_finite() or v<0 or v!=v.to_integral_value() or r.get("currency_type")!="BRL":
                        continue
                    valores[r["fare_id"]]=int(v)
                except (InvalidOperation,KeyError,ValueError):
                    continue
            for r in ler_csv(z,"fare_rules.txt"):
                if r.get("fare_id") in valores and r.get("route_id"):
                    tarifas.append({"route_id":r["route_id"],"fare_id":r["fare_id"],
                                    "centavos":valores[r["fare_id"]],"origin_id":r.get("origin_id"),
                                    "destination_id":r.get("destination_id"),"contains_id":r.get("contains_id")})
        return {"sha256":hashlib.sha256(dados).hexdigest(),"inventario":inventario,
                "feed_info":info,"tarifas_candidatas":tarifas,"calendario_excecoes":"calendar_dates.txt" in nomes}

class Tabelas(HTMLParser):
    def __init__(self):
        super().__init__()
        self.linhas=[]; self.linha=None; self.celula=None; self.texto=[]
    def handle_starttag(self,tag,attrs):
        if tag=="tr": self.linha=[]
        if tag in ("td","th") and self.linha is not None: self.celula=[]
    def handle_data(self,data):
        self.texto.append(data)
        if self.celula is not None: self.celula.append(data)
    def handle_endtag(self,tag):
        if tag in ("td","th") and self.celula is not None and self.linha is not None:
            self.linha.append(" ".join(" ".join(self.celula).split())); self.celula=None
        if tag=="tr" and self.linha is not None:
            self.linhas.append(self.linha); self.linha=None

def normalizar(s):
    import unicodedata
    return " ".join(unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode().casefold().split())

def tarifas_sptrans(html):
    p=Tabelas(); p.feed(html)
    texto=" ".join(" ".join(p.texto).split())
    m=re.search(r"Atualizado em\s+(\d{2}/\d{2}/\d{4})",texto,re.I)
    if not m: raise ValueError("Data de vigência/atualização não encontrada.")
    data=datetime.strptime(m.group(1),"%d/%m/%Y").date()
    if data>datetime.now(SP).date(): raise ValueError("Data de fonte futura.")
    esperados={}
    for linha in p.linhas:
        if len(linha)!=2: continue
        nome=normalizar(linha[0])
        v=re.fullmatch(r"R\$\s*(\d+),(\d{2})",linha[1])
        if not v: continue
        for perfil,rotulo in (("comum","comum"),("vale_transporte","vale-transporte"),("estudante","estudante")):
            for tipo,chave in (("onibus","onibus"),("trilhos","sistema metroferroviario")):
                if nome==f"credito eletronico {rotulo} {chave}":
                    k=f"{perfil}_{tipo}"
                    if k in esperados: raise ValueError("Tarifa duplicada.")
                    esperados[k]=int(v.group(1))*100+int(v.group(2))
            if nome==f"integracao onibus + sistema metroferroviario {rotulo}":
                k=f"{perfil}_integrada"
                if k in esperados: raise ValueError("Tarifa duplicada.")
                esperados[k]=int(v.group(1))*100+int(v.group(2))
        if nome=="dinheiro onibus":
            if "dinheiro" in esperados:
                raise ValueError("Tarifa duplicada.")
            esperados["dinheiro"]=int(v.group(1))*100+int(v.group(2))
    if len(esperados)!=10 or not all(0<v<10000 for v in esperados.values()):
        raise ValueError("Tabela vigente incompleta ou inválida; não publicar.")
    return {"data_fonte":data.isoformat(),"valores":esperados,"fonte":SPTRANS,
            "sha256":hashlib.sha256(html.encode()).hexdigest()}

def gravar_json(path, dados):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=path.parent,delete=False) as f:
        json.dump(dados,f,ensure_ascii=False,indent=2); nome=f.name
    os.replace(nome,path)

def executar(pasta, aplicar_gtfs=False):
    pasta=Path(pasta); pasta.mkdir(parents=True,exist_ok=True)
    rel={"verificado_em":datetime.now(SP).isoformat(),"fontes":{}}
    def tarefa(nome,fn):
        try: rel["fontes"][nome]={"status":"coletado",**fn()}
        except Exception as exc: rel["fontes"][nome]={"status":"falha","erro":f"{type(exc).__name__}: {exc}"}
    def sptrans():
        candidato=tarifas_sptrans(baixar(SPTRANS,4*1024**2).decode("utf-8"))
        from backend.src.rotas.tarifas_reais import VALORES
        atual={f"{p}_{t}":v for p,vs in VALORES.items() for t,v in zip(("onibus","trilhos","integrada"),vs)}
        atual["dinheiro"]=530
        candidato["mudancas"]={k:{"atual":atual.get(k),"oficial":v} for k,v in candidato["valores"].items() if atual.get(k)!=v}
        gravar_json(pasta/"sptrans-candidato.json",candidato)
        return {"mudancas":candidato["mudancas"],"publicacao":"revisao_necessaria"}
    def artesp():
        r=recurso_artesp(json.loads(baixar(CKAN,4*1024**2)))
        dados=baixar(r["url"],MAX_ZIP)
        i=inspecionar_gtfs(dados)
        gravar_json(pasta/"artesp-candidato.json",{**r,**i})
        return {**r,"sha256":i["sha256"],"inventario":i["inventario"],"tarifas_candidatas":len(i["tarifas_candidatas"]),
                "publicacao":"revisao_regional_necessaria"}
    tarefa("sptrans_tarifas",sptrans)
    tarefa("artesp_gtfs_tarifas",artesp)
    # Somente feeds regionais explicitamente configurados podem ser publicados.
    # O GTFS estadual detectado acima não é uma fonte regional automaticamente.
    for sistema in ("sptrans","metroferroviario","emtu"):
        url=os.getenv("CITIZEN_GTFS_"+sistema.upper()+"_URL")
        if not url:
            rel["fontes"][sistema+"_gtfs"]={"status":"nao_configurado"}
            continue
        def regional(sistema=sistema,url=url):
            dados=baixar(url,MAX_ZIP); i=inspecionar_gtfs(dados)
            if not aplicar_gtfs:
                return {"sha256":i["sha256"],"publicacao":"somente_validacao"}
            from .importar_gtfs import importar_gtfs
            with tempfile.TemporaryDirectory() as d:
                arquivo=Path(d)/f"{sistema}.zip"; arquivo.write_bytes(dados)
                res=importar_gtfs(sistema,arquivo,url,origem_dados="real",proteger_atualizacao=True)
            return {"sha256":i["sha256"],"publicacao":res["status"]}
        tarefa(sistema+"_gtfs",regional)
    gravar_json(pasta/"resumo.json",rel)
    print(json.dumps(rel,ensure_ascii=False,indent=2))
    return not any(v["status"]=="falha" for v in rel["fontes"].values())

def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument("--saida",default="evidencias-atualizacao")
    p.add_argument("--aplicar-gtfs",action="store_true")
    args=p.parse_args(argv)
    return 0 if executar(args.saida,args.aplicar_gtfs) else 1

if __name__=="__main__":
    raise SystemExit(main())
