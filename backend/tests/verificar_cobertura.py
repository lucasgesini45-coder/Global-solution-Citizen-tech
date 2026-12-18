"""Falha a CI se qualquer módulo crítico ficar abaixo da meta de linhas."""
import json
from pathlib import Path

MODULOS = (
    "backend/src/transitous_api.py",
    "backend/src/enderecos_api.py",
    "backend/src/rotas/tarifas_reais.py",
    "backend/src/rotas/tarifas_artesp.py",
    "backend/src/rotas/integracoes_artesp.py",
    "backend/src/transporte/cobertura.py",
    "backend/src/transporte/atualizacao.py",
    "backend/src/transporte/importar_gtfs.py",
)
META = 85

def verificar(relatorio):
    arquivos = {nome.replace("\\", "/"): dados for nome, dados in relatorio["files"].items()}
    falhas=[]
    for caminho in MODULOS:
        arquivo = arquivos.get(caminho)
        resumo=arquivo["summary"] if arquivo else {}
        total=resumo.get("num_statements",0)
        cobertas=resumo.get("covered_lines",0)
        percentual=100*cobertas/total if total else 0
        print(f"{caminho}: {percentual:.2f}% ({cobertas}/{total})")
        if not total or cobertas*100 < META*total:
            falhas.append(caminho)
    return falhas

if __name__=="__main__":
    falhas=verificar(json.loads(Path("cobertura-testes.json").read_text(encoding="utf-8")))
    if falhas:
        raise SystemExit("Cobertura abaixo de 85%: "+", ".join(falhas))
