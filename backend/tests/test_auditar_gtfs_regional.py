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
