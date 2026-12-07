"""Reprodução reduzida das etapas observadas no artefato 16062429633."""
from datetime import datetime,date
from unittest.mock import patch
import pytest
from backend.src.rotas.tarifas_reais import calcular_tarifa_real, operador_publicado, transferencia_documentada
from backend.src.transitous_api import _etapas

@pytest.fixture(autouse=True)
def relogio():
    with patch("backend.src.rotas.tarifas_reais.datetime",wraps=datetime) as m:
        m.now.return_value=datetime.fromisoformat("2026-12-07T09:00:00-03:00")
        yield

def bus(codigo, hora, artesp=False, dia="07"):
    return {"modal":"BUS","linha":codigo,"route_short_name":codigo,
            "route_id":("br-ARTESP_" if artesp else "br-sao-paulo_")+codigo,
            "operador":"ARTESP" if artesp else "SPTRANS",
            "agency_url":"http://www.artesp.sp.gov.br" if artesp else "http://www.sptrans.com.br",
            "embarque":f"2026-12-{dia}T{hora}:00-03:00"}

def ferro(codigo, de, para, hora, dia="07"):
    return {"modal":"SUBWAY" if codigo.startswith("METRÔ") else "REGIONAL_RAIL","operador":"SPTRANS",
            "route_short_name":codigo,"route_id":"br-sao-paulo_"+codigo,
            "agency_url":"http://www.sptrans.com.br/?versao=051226",
            "de":de,"para":para,"embarque":f"2026-12-{dia}T{hora}:00-03:00"}

def test_h08_dois_cartoes_sem_desconto():
    etapas=[bus("563","11:06",True),bus("707A-10","12:20")]
    r=calcular_tarifa_real(etapas,"top_bilhete_unico")
    assert r["status"]=="parcial" and r["total_centavos"] is None
    ref=r["referencias_integracao"][0]
    assert ref["centavos"]==1070
    assert [c["centavos"] for c in ref["componentes"]]==[540,530]
    assert len(ref["fontes_adicionais"])==1
    assert calcular_tarifa_real(etapas,"top")["total_centavos"] is None
    assert calcular_tarifa_real([etapas[0]],"top_bilhete_unico")["total_centavos"]==540
    assert calcular_tarifa_real([etapas[1]],"top_bilhete_unico")["total_centavos"]==530

def test_h08_fora_de_ordem_e_vigencia():
    for etapas in ([bus("563","11:06",True),bus("707A-10","10:20")],
                    [bus("563","11:06",True),bus("707A-10","12:20",dia="08")],
                    [bus("563","11:06",True),{**bus("707A-10","12:20"),"embarque":None}],
                    [bus("386","11:06",True),bus("707A-10","12:20")]):
        r=calcular_tarifa_real(etapas,"top_bilhete_unico")
        assert r["total_centavos"] is None and not r.get("referencias_integracao")

def test_h09_linha_056_e_linha5():
    e=bus("056","10:58",True)
    r=calcular_tarifa_real([e],"top")
    assert r["total_centavos"]==720 and "52390" in r["fonte"]
    r=calcular_tarifa_real([e,ferro("METRÔ L5","Campo Limpo","Santa Cruz","12:00")],"top")
    assert r["total_centavos"] is None and r["referencias_integracao"][0]["centavos"]==720
    assert calcular_tarifa_real([e,ferro("METRÔ L5","Campo Limpo","Santa Cruz","12:00")],"top","vale_transporte",True)["referencias_integracao"][0]["centavos"]==772

def test_h11_santa_cruz():
    etapas=[bus("695T-10","10:20",dia="12"),ferro("METRÔ L5","Campo Limpo","Santa Cruz","10:27","12"),ferro("METRÔ L1","Santa Cruz","Sé","11:11","12")]
    r=calcular_tarifa_real(etapas,"bilhete_unico")
    assert r["status"]=="parcial" and r["total_centavos"] is None
    assert r["referencias_integracao"][0]["centavos"]==938
    assert "Santa Cruz" in r["motivo"]

def test_h12_pinheiros_alias_e_geometria_ausente():
    a=ferro("CPTM L09","Osasco","Pinheiros","10:42")
    b=ferro("METRÔ L4","Pinheiros Metrô","Paulista","11:01")
    r=calcular_tarifa_real([a,{"modal":"WALK","geometria_disponivel":False},b],"bilhete_unico")
    assert r["status"]=="parcial" and r["total_centavos"] is None
    assert r["referencias_integracao"][0]["centavos"]==540
    assert transferencia_documentada({**a,"para":"Pinheiros Metrô"},{**b,"de":"Pinheiros"}) is not None
    assert transferencia_documentada(a,{**b,"de":"Terminal Pinheiros"}) is None
    assert transferencia_documentada(a,{**b,"route_id":"outro"}) is None
    assert not calcular_tarifa_real([a,b],"dinheiro").get("referencias_integracao")
    assert not calcular_tarifa_real([a,bus("695T-10","10:50"),b],"bilhete_unico").get("referencias_integracao")

def test_operador_publicado_sem_sobrescrever_feed():
    e=ferro("CPTM L09","Osasco","Pinheiros","10:42")
    assert operador_publicado(e,date(2026,12,7))["operador_publicado"]=="ViaMobilidade"
    assert operador_publicado(ferro("METRÔ L4","Pinheiros","Paulista","11:01"),date(2026,12,7))["operador_publicado"]=="ViaQuatro"
    assert operador_publicado(e,date(2027,1,1))=={}
    assert operador_publicado({**e,"route_id":"outro"},date(2026,12,7))=={}
    v={"legs":[{"mode":"REGIONAL_RAIL","agencyName":"SPTRANS","routeId":"br-sao-paulo_CPTM L09","routeShortName":"CPTM L09","agencyUrl":"http://www.sptrans.com.br","duration":600,"startTime":"2026-12-07T13:42:00Z","endTime":"2026-12-07T13:52:00Z"}]}
    etapas,_=_etapas(v)
    assert etapas[0]["operador"]=="SPTRANS" and etapas[0]["operador_publicado"]=="ViaMobilidade"
    assert etapas[0]["geometria_disponivel"] is False and etapas[0]["trajeto"]==[]
