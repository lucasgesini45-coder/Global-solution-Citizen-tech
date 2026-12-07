"""Aquisição versionada para revisão documental, sem publicação ou importação.
O espelho público SPTrans não é uma segunda fonte de operação em tempo real.
"""
import argparse
from collections import Counter
from datetime import date, datetime, timezone
import io
import json
from pathlib import Path
import re
from urllib.parse import urlparse
from urllib.request import Request, HTTPRedirectHandler, build_opener
import zipfile
from backend.src.transporte.atualizacao import baixar, inspecionar_gtfs, ler_csv, MAX_ZIP, gravar_json, normalizar

SPTRANS_URL = "https://files.mobilitydatabase.org/mdb-8/mdb-8-202612070038/mdb-8-202612070038.zip"
ARTESP_URL = "https://dadosabertos.artesp.sp.gov.br/dataset/92e8bb31-df66-4700-ad9a-42a48f04fb7f/resource/061f18c6-e294-42ca-92ce-52d3030ee12d/download/artesp_gtfs.zip"
PRODUTOR = "https://www.sptrans.com.br/desenvolvedores"
CATALOGO = "https://mobilitydatabase.org/feeds/gtfs/mdb-8"
DATAS = (date(2026,12,7), date(2026,12,12))
ALVOS_ONIBUS = ("702U-10","6007-10","647P-10","809D-10","809L-10","707A-10","857R-10","695T-10")
ALVOS_TRILHOS = (1,2,4,5,8,9,11)
ALVOS_ARTESP = ("056","563")
DIAS = ("monday","tuesday","wednesday","thursday","friday","saturday","sunday")

def validar_espelho(url):
    u=urlparse(url)
    arquivo="/mdb-8/mdb-8-202612070038/mdb-8-202612070038.zip"
    caminhos={"files.mobilitydatabase.org":arquivo,
              "storage.googleapis.com":"/mobilitydata-datasets-prod"+arquivo}
    if u.scheme!="https" or u.hostname not in caminhos or u.path!=caminhos.get(u.hostname) or u.username or u.password or u.port not in (None,443):
        raise ValueError("URL não corresponde à cópia datada autorizada para auditoria.")
    return url

class RedirecionamentoEspelho(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validar_espelho(newurl)
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def baixar_espelho():
    opener=build_opener(RedirecionamentoEspelho())
    with opener.open(Request(validar_espelho(SPTRANS_URL),headers={"User-Agent":"CitizenTechFIAP/0.4 (academic GTFS audit)"}),timeout=60) as r:
        validar_espelho(r.geturl())
        dados=r.read(MAX_ZIP+1)
    if len(dados)>MAX_ZIP:
        raise ValueError("ZIP acima do limite.")
    return dados

def linha_ferroviaria(r):
    if r.get("route_type") not in ("0","1","2","12","109","400","401","402","403","405"):
        return None
    for campo in ("route_id","route_short_name","route_long_name"):
        m=re.search(r"(?:linha|line|l)\s*0*(\d{1,2})\b",normalizar(r.get(campo,"")))
        if m:
            return int(m.group(1))
    return None

def servicos_ativos(z, dia):
    data=dia.strftime("%Y%m%d")
    ativos=set()
    if "calendar.txt" in z.namelist():
        for r in ler_csv(z,"calendar.txt"):
            if r["start_date"]<=data<=r["end_date"] and r[DIAS[dia.weekday()]]=="1":
                ativos.add(r["service_id"])
    if "calendar_dates.txt" in z.namelist():
        for r in ler_csv(z,"calendar_dates.txt"):
            if r["date"]==data:
                if r["exception_type"]=="1":
                    ativos.add(r["service_id"])
                elif r["exception_type"]=="2":
                    ativos.discard(r["service_id"])
    return ativos

def inventariar(dados, fonte):
    i=inspecionar_gtfs(dados)
    with zipfile.ZipFile(io.BytesIO(dados)) as z:
        rotas=list(ler_csv(z,"routes.txt"))
        ag=list(ler_csv(z,"agency.txt"))
        viagens=list(ler_csv(z,"trips.txt"))
        freq=list(ler_csv(z,"frequencies.txt")) if "frequencies.txt" in z.namelist() else []
        por_id={r["route_id"]:r for r in rotas}
        alvos={}
        if fonte=="sptrans":
            for linha in ALVOS_ONIBUS:
                alvos[linha]=[r["route_id"] for r in rotas if linha in (r["route_id"],r.get("route_short_name"))]
            for linha in ALVOS_TRILHOS:
                alvos["L"+str(linha)]=[r["route_id"] for r in rotas if linha_ferroviaria(r)==linha]
        else:
            for linha in ALVOS_ARTESP:
                alvos[linha]=[r["route_id"] for r in rotas if linha in (r["route_id"],r.get("route_short_name"))]
        rel={}
        for dia in DATAS:
            ativos=servicos_ativos(z,dia)
            cont=Counter(v["route_id"] for v in viagens if v["service_id"] in ativos)
            rel[dia.isoformat()]={k:sum(cont[rid] for rid in ids) for k,ids in alvos.items()}
        freq_ids={f["trip_id"] for f in freq}
        return {"sha256":i["sha256"],"bytes_zip":len(dados),"inventario":i["inventario"],
                "feed_info":i["feed_info"],"arquivos":sorted(z.namelist()),
                "agencias":ag,"tipos_rota":dict(Counter(r.get("route_type") for r in rotas)),
                "linhas_ferroviarias":[{k:r.get(k) for k in ("route_id","route_short_name","route_long_name","route_type","agency_id")} for r in rotas if linha_ferroviaria(r) is not None],
                "alvos":{k:[{x:por_id[rid].get(x) for x in ("route_id","route_short_name","route_long_name","route_type","agency_id")} for rid in ids] for k,ids in alvos.items()},
                "templates_ativos_por_data":rel,"linhas_ausentes":[k for k,v in alvos.items() if not v],
                "frequencias_registros":len(freq),"frequencias_exact_times":dict(Counter(f.get("exact_times") or "ausente" for f in freq)),
                "viagens_com_frequencias":len(freq_ids),"calendario_excecoes":i["calendario_excecoes"],
                "tarifas_candidatas":len(i["tarifas_candidatas"]),
                "aviso":"Templates ativos não são quantidade de partidas efetivas; frequências sem exact_times=1 não comprovam minuto fixo."}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--saida",default="evidencias-aquisicao-gtfs")
    args=p.parse_args()
    pasta=Path(args.saida); pasta.mkdir(parents=True,exist_ok=True)
    resumo={"consultado_em":datetime.now(timezone.utc).isoformat(),"publicacao":"nenhuma","fontes":{}}
    for nome,url,coletar,proveniencia in (
        ("sptrans",SPTRANS_URL,baixar_espelho,"Cópia arquivada do feed SPTrans na Mobility Database, 07/12/2026; não download direto da produtora."),
        ("artesp",ARTESP_URL,lambda:baixar(ARTESP_URL,MAX_ZIP),"Download oficial direto ARTESP, recurso publicado como 03/12/2026.")):
        try:
            dados=coletar()
            info=inventariar(dados,nome)
            arquivo=pasta/(nome+".zip")
            arquivo.write_bytes(dados)
            rel={"status":"coletado","url":url,"proveniencia":proveniencia,**info}
            gravar_json(pasta/(nome+".json"),rel)
            resumo["fontes"][nome]={"status":"coletado","sha256":info["sha256"],"bytes":len(dados),
                 "inventario":info["inventario"],"tipos_rota":info["tipos_rota"],
                 "linhas_ausentes":info["linhas_ausentes"],"templates_ativos_por_data":info["templates_ativos_por_data"]}
        except Exception as e:
            resumo["fontes"][nome]={"status":"falha","erro":f"{type(e).__name__}: {e}","url":url}
    gravar_json(pasta/"resumo.json",resumo)
    print(json.dumps(resumo,ensure_ascii=False,indent=2),flush=True)
    return 0 if all(v["status"]=="coletado" for v in resumo["fontes"].values()) else 1
if __name__=="__main__":
    raise SystemExit(main())
