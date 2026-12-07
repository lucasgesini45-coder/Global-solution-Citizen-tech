"""Consultas reais, sem mocks. Nunca aprova automaticamente uma viagem."""
import json
from datetime import datetime, timedelta, time as hora
from pathlib import Path
from time import sleep
from zoneinfo import ZoneInfo
from unittest.mock import patch

from fastapi import HTTPException
from backend.src import transitous_api, enderecos_api
from backend.src.enderecos_api import RotaRealPedido, rota_real

CASOS = json.loads("[[\"H01\",\"Praça da Sé, São Paulo\",\"Terminal Parque Dom Pedro II, São Paulo\",\"onibus\",\"municipal\"],[\"H02\",\"Terminal Santo Amaro, São Paulo\",\"Terminal João Dias, São Paulo\",\"onibus\",\"municipal\"],[\"H03\",\"Terminal Pinheiros, São Paulo\",\"Terminal Lapa, São Paulo\",\"onibus\",\"municipal\"],[\"H04\",\"Estação Sé, São Paulo\",\"Estação Tucuruvi, São Paulo\",\"ferroviario\",\"metro\"],[\"H05\",\"Estação Paraíso, São Paulo\",\"Estação Vila Prudente, São Paulo\",\"ferroviario\",\"metro\"],[\"H06\",\"Estação Luz, São Paulo\",\"Estação Brás, São Paulo\",\"ferroviario\",\"trem\"],[\"H07\",\"Estação Osasco, Osasco\",\"Estação Carapicuíba, Carapicuíba\",\"ferroviario\",\"trem\"],[\"H08\",\"Praça da Igreja Matriz, Embu-Guaçu\",\"Terminal Santo Amaro, São Paulo\",\"onibus\",\"intermunicipal\"],[\"H09\",\"Largo 21 de Abril, Embu das Artes\",\"Terminal Campo Limpo, São Paulo\",\"onibus\",\"intermunicipal\"],[\"H10\",\"Terminal Campo Limpo, São Paulo\",\"Estação Trianon-Masp, São Paulo\",\"todos\",\"integracao\"],[\"H11\",\"Terminal Capelinha, São Paulo\",\"Estação Sé, São Paulo\",\"todos\",\"integracao\"],[\"H12\",\"Estação Osasco, Osasco\",\"Estação Consolação, São Paulo\",\"todos\",\"integracao\"]]")
SP = ZoneInfo("America/Sao_Paulo")
PASTA = Path("evidencias-homologacao")
FONTE = "https://www.sptrans.com.br/tarifas"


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
            a, b = enderecos_api._buscar_cache(origem), enderecos_api._buscar_cache(destino)
            evidencia["candidatos_geocodificacao"] = {"origem":a,"destino":b}
            if not a or not b:
                raise ValueError("Geocodificação sem candidatos; não inventar coordenadas.")
            # Primeiro candidato é provisório; revisão humana obrigatória.
            evidencia["coordenadas_provisorias"] = {"origem":a[0],"destino":b[0]}
            pedido = RotaRealPedido(origem=a[0], destino=b[0], modal=modal, partida=partida,
                                   pagamento="bilhete_unico", perfil_tarifario="comum")
            with patch.object(transitous_api, "_json_http", side_effect=capturar):
                resposta = rota_real(pedido)
            evidencia["resposta_app"] = resposta
            alternativas = resposta.get("alternativas", [])
            evidencia["verificacoes"] = {
                "alternativas":len(alternativas),
                "cronologia_consistente":sum(r.get("validacao_horarios")=="cronologia_consistente" for r in alternativas),
                "tarifas_confirmadas":sum(r.get("tarifa",{}).get("status")=="confirmada" for r in alternativas),
                "geometria_completa":sum(r.get("geometria_completa") is True for r in alternativas),
                "operadores":sorted({e["operador"] for r in alternativas for e in r.get("etapas",[]) if e.get("operador")}),
                "categoria_requer_revisao":categoria,
            }
            evidencia["status"] = "consulta_real_pendente_revisao"
        except HTTPException as exc:
            evidencia.update(status="bloqueada", erro=str(exc.detail), http=exc.status_code)
        except Exception as exc:
            evidencia.update(status="bloqueada", erro=f"{type(exc).__name__}: {exc}")
        (PASTA/f"{id_}.json").write_text(json.dumps(evidencia, ensure_ascii=False, indent=2),encoding="utf-8")
        resumo={k:evidencia[k] for k in ("id","status","categoria","partida_solicitada")}
        resumo.update({k:evidencia[k] for k in ("erro","verificacoes") if k in evidencia})
        resultados.append(resumo)
        print(json.dumps(resumo, ensure_ascii=False),flush=True)
        sleep(2)
    (PASTA/"resumo.json").write_text(json.dumps(resultados,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Consultas reais com resposta: {sum(r['status']=='consulta_real_pendente_revisao' for r in resultados)}/12. Aprovação independente pendente.",flush=True)

if __name__=="__main__":
    main()
