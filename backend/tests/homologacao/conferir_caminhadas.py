"""Conferência de consistência de caminhadas em evidência arquivada.
Não constitui validação cartográfica independente.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import zipfile

INDICES=(5,1,5,1,1,1,1,16,4,11,1,2)
RAIO=6371000

def distancia(a,b):
    for p in (a,b):
        if len(p)!=2 or not all(type(v) in (int,float) and math.isfinite(v) for v in p) or abs(p[0])>90 or abs(p[1])>180:
            raise ValueError("Coordenada inválida")
    p,q=map(math.radians,(a[0],b[0]))
    h=math.sin((q-p)/2)**2+math.cos(p)*math.cos(q)*math.sin(math.radians(b[1]-a[1])/2)**2
    return 2*RAIO*math.asin(min(1,math.sqrt(max(0,h))))

def conferir_etapa(e):
    g=e.get("trajeto") or []
    m=e.get("distancia_m")
    if m is not None and (type(m) not in (int,float) or not math.isfinite(m) or m<0):
        raise ValueError("Distância inválida")
    l=sum(distancia(a,b) for a,b in zip(g,g[1:])) if len(g)>=2 else None
    return {"de":e.get("de"),"para":e.get("para"),"distancia_app_m":m,
            "comprimento_geometria_m":round(l,3) if l is not None else None,
            "diferenca_m":round(l-m,3) if l is not None and m is not None else None,
            "duracao_segundos":e.get("duracao_segundos")}

def executar(arquivo):
    p=Path(arquivo)
    res=[]
    with zipfile.ZipFile(p) as z:
        for i,j in enumerate(INDICES,1):
            k=f"H{i:02}"
            r=json.loads(z.read(k+".json"))["resposta_app"]["alternativas"][j-1]
            etapas=[conferir_etapa(e) for e in r["etapas"] if e["modal"]=="WALK"]
            res.append({"id":k,"alternativa":j,"caminhada_total_app_m":r["caminhada_m"],
                "soma_geometria_disponivel_m":round(sum(e["comprimento_geometria_m"] or 0 for e in etapas),2),"etapas":etapas})
    return {"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"metodo":"Haversine (R=6371000 m), pontos consecutivos do traçado do próprio Transitous; não é fonte cartográfica independente.","viagens":res}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("arquivo");p.add_argument("--saida",default="auditoria-caminhadas-pessoa2.json");a=p.parse_args()
    Path(a.saida).write_text(json.dumps(executar(a.arquivo),ensure_ascii=False,indent=2),encoding="utf-8")
