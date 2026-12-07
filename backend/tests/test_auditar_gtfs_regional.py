from backend.tests.homologacao.auditar_gtfs_regional import extremos, seleciona, MUNICIPIOS

def test_extremos_com_hifen_interno_e_alias():
    assert len(MUNICIPIOS)==39
    assert extremos("OSASCO (TERMINAL - KM 21) - SP (BUTANTA)")==("osasco","sao paulo")
    assert extremos("EMBU-GUACU (CENTRO) - EMBU (CENTRO)")==("embu guacu","embu das artes")

def test_excluir_fora_e_ambiguos():
    assert extremos("JUNDIAI (CENTRO) - SAO PAULO (CENTRO)") is None
    assert extremos("DUTRA (GUARULHOS) - VILA PRUDENTE") is None
    assert extremos("OSASCO - COTIA - BARUERI") is None

def test_separar_modais_e_excluir_l7():
    r={"route_id":"CPTM L07","route_type":"2"}
    assert not seleciona(r,"metroferroviario") and not seleciona(r,"sptrans")
    assert seleciona({"route_id":"CPTM L09","route_type":"2"},"metroferroviario")
    assert seleciona({"route_id":"563","route_type":"3","route_long_name":"EMBU-GUACU (CENTRO) - SAO PAULO (CENTRO)"},"emtu")


def test_metadados_individuais_e_hash(tmp_path):
    import json
    import pytest
    from backend.tests.homologacao.auditar_gtfs_regional import HASHES, ler_fontes
    resumo={"fontes":{}}
    for n,h in HASHES.items():
        resumo["fontes"][n]={"status":"coletado","sha256":h}
        (tmp_path/(n+".json")).write_text(json.dumps({"status":"coletado","sha256":h,"url":"https://example.org/"+n+".zip"}))
    (tmp_path/"resumo.json").write_text(json.dumps(resumo))
    assert ler_fontes(tmp_path)["sptrans"]["url"]=="https://example.org/sptrans.zip"
    (tmp_path/"sptrans.json").write_text(json.dumps({"status":"coletado","sha256":"outro","url":"https://example.org/sptrans.zip"}))
    with pytest.raises(ValueError,match="Metadados"):
        ler_fontes(tmp_path)

def test_recorte_exclui_viagens_sem_horarios_e_linhas_vazias(tmp_path):
    import io
    import zipfile
    from backend.tests.homologacao.auditar_gtfs_regional import recortar, linhas
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as z:
        z.writestr("agency.txt","agency_id,agency_name\nA,ARTESP\n")
        z.writestr("routes.txt","route_id,agency_id,route_long_name,route_type\n1,A,OSASCO - COTIA,3\n2,A,OSASCO - BARUERI,3\n3,A,JUNDIAI - OSASCO,3\n")
        z.writestr("trips.txt","route_id,service_id,trip_id\n1,D,T1\n1,D,T2\n2,D,T3\n3,D,T4\n")
        z.writestr("stop_times.txt","trip_id,stop_id,stop_sequence\nT1,P1,1\nT1,P2,2\nT4,P3,1\nT4,P4,2\n")
        z.writestr("stops.txt","stop_id,stop_name\nP1,A\nP2,B\nP3,C\nP4,D\n")
        z.writestr("calendar.txt","service_id\nD\n")
        z.writestr("fare_rules.txt","fare_id,route_id\nF1,1\nF2,2\nF3,3\n")
        z.writestr("fare_attributes.txt","fare_id,price,currency_type\nF1,5.4,BRL\nF2,7,BRL\nF3,8,BRL\n")
    arq=tmp_path/"recorte.zip"
    r=recortar(b.getvalue(),arq,"emtu")
    q=r["qualidade_fonte"]
    assert q["linhas_candidatas"]==2 and q["viagens_candidatas"]==3
    assert q["viagens_sem_stop_times"]==2 and q["linhas_sem_viagem_importavel"]==["2"]
    assert q["viagens_descartadas_por_linha"]=={"1":1,"2":1}
    assert r["rotas"]==["1"] and q["linhas_importaveis"]==1
    with zipfile.ZipFile(arq) as z:
        assert [x["trip_id"] for x in linhas(z,"trips.txt")]==["T1"]
        assert [x["stop_id"] for x in linhas(z,"stops.txt")]==["P1","P2"]
        assert [x["fare_id"] for x in linhas(z,"fare_attributes.txt")]==["F1"]
