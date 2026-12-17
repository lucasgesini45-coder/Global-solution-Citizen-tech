from datetime import date, datetime, timedelta
from copy import deepcopy
import pytest
from backend.src.estimativa_tarifa import estimar_tarifas

HOJE = date(2026,12,16)


def viagem(n=2, inicio="2026-12-16T09:00:00-03:00", intervalo=20):
    instante = datetime.fromisoformat(inicio)
    return {"legs":[{"mode":"BUS","agencyName":"SPTRANS","agencyUrl":"http://www.sptrans.com.br/?versao=141226",
        "routeId":f"linha-{i}","tripId":f"viagem-{i}",
        "startTime":(instante+timedelta(minutes=i*intervalo)).isoformat(),
        "endTime":(instante+timedelta(minutes=i*intervalo+10)).isoformat()} for i in range(n)]}


def valores(v, **kw):
    return [c["centavos"] for c in estimar_tarifas(v,hoje=kw.get("hoje",HOJE))["cenarios"]]


def test_dois_onibus_sem_mutacao():
    v=viagem(); original=deepcopy(v)
    assert valores(v)==[530,1060]
    assert v==original


@pytest.mark.parametrize("n,intervalo,comum",[(4,20,530),(5,20,1060),(2,180,530),(2,181,1060)])
def test_limites_integracao(n,intervalo,comum):
    assert valores(viagem(n,intervalo=intervalo))==[comum,n*530]


@pytest.mark.parametrize("dia",["2026-12-20","2026-12-25","2026-01-25"])
def test_gratuidade(dia):
    assert valores(viagem(inicio=dia+"T09:00:00-03:00"))==[0,0]


def test_data_local_e_virada_do_dia():
    assert valores(viagem(inicio="2026-12-21T01:00:00Z"))==[0,0]
    assert valores(viagem(inicio="2026-12-20T23:50:00-03:00"))==[]


@pytest.mark.parametrize("campo,valor",[
    ("agencyUrl","https://sptrans.com.br.evil.test"),("agencyName","EMTU"),
    ("mode","SUBWAY"),("startTime","2026-12-16T09:00:00"),
    ("endTime","invalido"),("startTime",None),("agencyUrl",None)])
def test_nao_aplica_a_operadores_ou_horarios_desconhecidos(campo,valor):
    v=viagem();v["legs"][0][campo]=valor
    assert valores(v)==[]


def test_regra_expirada_e_data_fora_vigencia():
    assert valores(viagem(),hoje=date(2027,1,1))==[]
    assert valores(viagem(inicio="2026-01-05T09:00:00-03:00"))==[]


def test_linha_repetida_ou_identificador_ausente():
    v=viagem();v["legs"][1]["routeId"]=v["legs"][0]["routeId"]
    assert valores(v)==[1060]
    v=viagem();v["legs"][0].pop("tripId")
    assert valores(v)==[1060]


def test_percurso_a_pe_nao_gera_cenario_de_onibus():
    assert valores({"legs":[{"mode":"WALK"}]})==[]


def test_viagem_repetida_nao_cobra_duas_vezes():
    v=viagem();v["legs"][1]["tripId"]=v["legs"][0]["tripId"]
    assert valores(v)==[]


def test_estimativa_chega_a_todas_alternativas(monkeypatch):
    from backend.src import transitous_api as api
    from backend.src.enderecos_api import Coordenadas
    original = api.estimar_tarifas
    monkeypatch.setattr(api, "estimar_tarifas", lambda v: original(v, hoje=HOJE))
    monkeypatch.setattr(api,"decodificar_polilinha",lambda _:[[-23.5,-46.6],[-23.6,-46.7]])
    v=viagem();v["duration"]=2400
    for i,l in enumerate(v["legs"]):
        l.update(duration=600,routeShortName=f"LINHA{i}",distance=2000)
    monkeypatch.setattr(api,"_json_http",lambda *a,**kw:{"itineraries":[v]})
    r=api.consultar_transitous(Coordenadas(lat=-23.5,lon=-46.6),Coordenadas(lat=-23.6,lon=-46.7),"onibus")
    assert r["tarifa_centavos"] is None
    assert [c["centavos"] for c in r["estimativa_tarifa"]["cenarios"]]==[530,1060]
    assert r["alternativas"][0]["estimativa_tarifa"]==r["estimativa_tarifa"]


@pytest.mark.parametrize("intervalo,comum", [(20,530),(180,530),(181,1060)])
def test_integracao_atravessa_meia_noite_sem_mudar_regra(intervalo,comum):
    v=viagem(inicio="2026-12-16T23:50:00-03:00",intervalo=intervalo)
    assert valores(v)==[comum,1060]


def test_meia_noite_convertida_de_utc():
    assert valores(viagem(inicio="2026-12-17T02:50:00Z"))==[530,1060]


@pytest.mark.parametrize("inicio",["2026-12-19T23:50:00-03:00","2026-12-20T23:50:00-03:00"])
def test_transicao_gratuidade_mantem_motivo_explicito(inicio):
    r=estimar_tarifas(viagem(inicio=inicio),hoje=HOJE)
    assert r["status"]=="indisponivel"
    assert "dia gratuito" in r["aviso"]
