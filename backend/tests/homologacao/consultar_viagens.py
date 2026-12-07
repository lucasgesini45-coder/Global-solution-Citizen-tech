"""Consultas reais, sem mocks. Nunca aprova automaticamente uma viagem."""
import json
from datetime import datetime, timedelta, time as hora
from pathlib import Path
from time import sleep, perf_counter
import math
from zoneinfo import ZoneInfo
from unittest.mock import patch
import unicodedata

from fastapi import HTTPException
from backend.src import transitous_api, enderecos_api
from backend.src.enderecos_api import RotaRealPedido, rota_real

CASOS = json.loads("[[\"H01\",\"Praça da Sé, São Paulo\",\"Terminal Parque Dom Pedro II, São Paulo\",\"onibus\",\"municipal\"],[\"H02\",\"Terminal Santo Amaro, São Paulo\",\"Terminal João Dias, São Paulo\",\"onibus\",\"municipal\"],[\"H03\",\"Terminal Pinheiros, São Paulo\",\"Terminal Lapa, São Paulo\",\"onibus\",\"municipal\"],[\"H04\",\"Estação Sé, São Paulo\",\"Estação Tucuruvi, São Paulo\",\"ferroviario\",\"metro\"],[\"H05\",\"Estação Paraíso, São Paulo\",\"Estação Vila Prudente, São Paulo\",\"ferroviario\",\"metro\"],[\"H06\",\"Estação Luz, São Paulo\",\"Estação Brás, São Paulo\",\"ferroviario\",\"trem\"],[\"H07\",\"Estação Osasco, Osasco\",\"Estação Carapicuíba, Carapicuíba\",\"ferroviario\",\"trem\"],[\"H08\",\"Terminal Rodoviário de Embu Guaçu, Embu-Guaçu\",\"Terminal Santo Amaro, São Paulo\",\"onibus\",\"intermunicipal\"],[\"H09\",\"Largo 21 de Abril, Embu das Artes\",\"Terminal Campo Limpo, São Paulo\",\"onibus\",\"intermunicipal\"],[\"H10\",\"Terminal Campo Limpo, São Paulo\",\"Estação Trianon-Masp, São Paulo\",\"todos\",\"integracao\"],[\"H11\",\"Terminal Capelinha, São Paulo\",\"Estação Sé, São Paulo\",\"todos\",\"integracao\"],[\"H12\",\"Estação Osasco, Osasco\",\"Estação Consolação, São Paulo\",\"todos\",\"integracao\"]]")
SP = ZoneInfo("America/Sao_Paulo")
PASTA = Path("evidencias-homologacao")
FONTE = "https://www.sptrans.com.br/tarifas"


PONTOS_FIXOS = json.loads("{\"Estação Sé, São Paulo\":[-23.5505,-46.6331,\"https://themetromap.com/pt-br/brazil/sao-paulo/sao-paulo-metro-and-urban-trains/stations/se\"],\"Estação Tucuruvi, São Paulo\":[-23.4801,-46.6032,\"https://themetromap.com/pt-br/brazil/sao-paulo/sao-paulo-metro-and-urban-trains/stations/tucuruvi\"],\"Estação Vila Prudente, São Paulo\":[-23.5845,-46.5819,\"https://veloamobilidade.com.br/estacao/vila-prudente\"],\"Estação Osasco, Osasco\":[-23.52783,-46.77592,\"https://mapcarta.com/pt/N184047839\"],\"Estação Consolação, São Paulo\":[-23.5577778,-46.6605556,\"https://pt.wikipedia.org/wiki/Esta%C3%A7%C3%A3o_Consola%C3%A7%C3%A3o\"],\"Terminal Rodoviário de Embu Guaçu, Embu-Guaçu\":[-23.83233,-46.81776,\"https://mapcarta.com/pt/W540101749\"]}")

def normalizar(texto):
    return " ".join(unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().casefold().split())

def candidatos(nome):
    if nome in PONTOS_FIXOS:
        lat, lon, fonte = PONTOS_FIXOS[nome]
        return [{"nome":nome,"lat":lat,"lon":lon,"fonte":fonte}]
    dados = enderecos_api._buscar_cache(nome)
    local = normalizar(nome.split(",")[0])
    # Só aceitar nome correspondente no início; aliases específicos registrados.
    aliases = {"estacao luz": ("estacao da luz",), "estacao bras": ("bras",),
               "estacao trianon-masp": ("trianon-masp",)}
    prefixos = (local,) + aliases.get(local, ())
    return [p for p in dados if any(normalizar(p["nome"]).split(",")[0] == n or
            normalizar(p["nome"]).split(",")[0].startswith(n+" - ") for n in prefixos)]

def categoria_compativel(rota, categoria):
    etapas = rota.get("etapas", [])
    modais = {e.get("modal") for e in etapas if e.get("modal") != "WALK"}
    rail = {"RAIL","REGIONAL_RAIL","SUBURBAN"}
    if categoria == "municipal":
        return modais == {"BUS"} and all(e.get("operador")=="SPTRANS" for e in etapas if e.get("modal")=="BUS")
    if categoria == "intermunicipal":
        return any(e.get("modal")=="BUS" and e.get("operador")=="ARTESP" for e in etapas)
    if categoria == "metro":
        return bool(modais) and modais <= {"SUBWAY","METRO"}
    if categoria == "trem":
        return bool(modais) and modais <= rail
    return len(modais) >= 2

def main():
    PASTA.mkdir(exist_ok=True)
    agora = datetime.now(SP)
    proximo_sabado = agora.date() + timedelta(days=(5-agora.weekday()) % 7 or 7)
    resultados = []
    for i, (id_, origem, destino, modal, categoria) in enumerate(CASOS):
        evidencia = {"id":id_, "origem_consulta":origem, "destino_consulta":destino,
                     "modal":modal, "categoria":categoria, "consultado_em":datetime.now(SP).isoformat(),
                     "status":"pendente", "fonte_tarifaria_referencia":FONTE, "respostas_provedor":[]}
        # Dois casos de sábado; restantes consultados no horário real da execução.
        partida = datetime.combine(proximo_sabado, hora(10), SP) if i in (2, 10) else datetime.now(SP)+timedelta(minutes=2)
        evidencia["partida_solicitada"] = partida.isoformat()
        original = transitous_api._json_http
        def capturar(url, **kwargs):
            dados = original(url, **kwargs)
            evidencia["respostas_provedor"].append({"url":url,"dados":dados})
            return dados
        try:
            a, b = candidatos(origem), candidatos(destino)
            evidencia["candidatos_geocodificacao"] = {"origem":a,"destino":b}
            if not a or not b:
                raise ValueError("Geocodificação sem candidatos; não inventar coordenadas.")
            # Primeiro candidato é provisório; revisão humana obrigatória.
            evidencia["coordenadas_provisorias"] = {"origem":a[0],"destino":b[0]}
            pedido = RotaRealPedido(origem=a[0], destino=b[0], modal=modal, partida=partida,
                                   pagamento="top_bilhete_unico" if id_=="H08" else "top" if categoria=="intermunicipal" else "bilhete_unico", perfil_tarifario="comum")
            inicio_medicao = perf_counter()
            with patch.object(transitous_api, "_json_http", side_effect=capturar):
                resposta = rota_real(pedido)
            evidencia["latencia_backend_segundos"] = round(perf_counter()-inicio_medicao,3)
            evidencia["resposta_app"] = resposta
            alternativas = resposta.get("alternativas", [])
            evidencia["verificacoes"] = {
                "alternativas":len(alternativas),
                "cronologia_consistente":sum(r.get("validacao_horarios")=="cronologia_consistente" for r in alternativas),
                "tarifas_confirmadas":sum(r.get("tarifa",{}).get("status")=="confirmada" for r in alternativas),
                "com_referencias_artesp":sum(bool(r.get("tarifa",{}).get("referencias_artesp")) for r in alternativas),
                "com_integracao_documentada":sum(bool(r.get("tarifa",{}).get("referencias_integracao")) for r in alternativas),
                "geometria_completa":sum(r.get("geometria_completa") is True for r in alternativas),
                "operadores":sorted({e["operador"] for r in alternativas for e in r.get("etapas",[]) if e.get("operador")}),
                "categoria_requer_revisao":categoria,
                "categoria_compativel":sum(categoria_compativel(r,categoria) for r in alternativas),
            }
            evidencia["status"] = "consulta_real_pendente_revisao"
        except HTTPException as exc:
            evidencia.update(status="bloqueada", erro=str(exc.detail), http=exc.status_code)
        except Exception as exc:
            evidencia.update(status="bloqueada", erro=f"{type(exc).__name__}: {exc}")
        (PASTA/f"{id_}.json").write_text(json.dumps(evidencia, ensure_ascii=False, indent=2),encoding="utf-8")
        resumo={k:evidencia[k] for k in ("id","status","categoria","partida_solicitada")}
        resumo.update({k:evidencia[k] for k in ("erro","verificacoes","latencia_backend_segundos") if k in evidencia})
        resultados.append(resumo)
        print(json.dumps(resumo, ensure_ascii=False),flush=True)
        sleep(2)
    (PASTA/"resumo.json").write_text(json.dumps(resultados,ensure_ascii=False,indent=2),encoding="utf-8")
    tempos=sorted(r["latencia_backend_segundos"] for r in resultados if "latencia_backend_segundos" in r)
    metricas={"amostras_sucesso":len(tempos),"p95_segundos":tempos[math.ceil(.95*len(tempos))-1] if tempos else None,
              "meta_segundos":5,"observacao":"Amostra pequena; mede backend com provedor real, sem geocodificação."}
    (PASTA/"metricas.json").write_text(json.dumps(metricas,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(metricas,ensure_ascii=False),flush=True)
    print(f"Consultas reais com resposta: {sum(r['status']=='consulta_real_pendente_revisao' for r in resultados)}/12. Aprovação independente pendente.",flush=True)

if __name__=="__main__":
    main()
