"""Catálogo de acessos documentados; não contém coordenadas de portas presumidas."""
import json
import re
import unicodedata
from pathlib import Path


def normalizar(valor):
    return ' '.join(''.join(c for c in unicodedata.normalize('NFKD', valor.casefold())
                           if not unicodedata.combining(c)).split())


def buscar_acessos(consulta, *, ref=None):
    caminho = Path(__file__).resolve().parents[1] / 'data' / 'acessos_locais.json'
    catalogo = json.loads(caminho.read_text(encoding='utf-8'))
    texto = normalizar(consulta)
    if not ref and len(texto) < 4:
        return []
    def tokens(frase):
        frase = re.sub(r"^av\.?\s+", "avenida ", normalizar(frase))
        return set(re.findall(r"\w+", frase)) - {"de", "da", "do", "e", "em", "no", "na", "saida", "entrada", "acesso"}

    palavras = tokens(texto)
    if not ref and (not palavras or palavras <= {"hospital", "bloco", "morumbi", "albert", "israelita", "sao", "paulo", "rua", "avenida"}):
        return []
    saida = []
    for local in catalogo["locais"]:
        if ref and ref != local.get("ref_entradas"):
            continue
        nomes = [local["nome"], *local.get("apelidos", [])]
        for acesso in local["acessos"]:
            termos = [acesso["nome"], *acesso.get("termos_busca", [])]
            por_nome = any(palavras <= tokens(nome + " " + termo)
                           for nome in nomes for termo in termos)
            por_endereco = len(palavras) >= 2 and any(p.isdigit() for p in palavras) and palavras <= tokens(acesso["endereco"])
            if por_nome or por_endereco:
                saida.append({
                    **{k: v for k, v in acesso.items() if k != "termos_busca"},
                    "local": local["nome"],
                    "coordenada_porta_confirmada": False,
                    "aviso": "Endereço do acesso informado pela instituição. O ponto exato da porta e a passagem sem degraus ainda precisam de confirmação.",
                })
    return saida
