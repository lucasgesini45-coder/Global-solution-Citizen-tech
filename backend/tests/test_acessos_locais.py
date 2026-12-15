from fastapi import HTTPException
from backend.src.acessos_locais import buscar_acessos
from backend.src import enderecos_api as api


def test_nome_ditado_e_variantes_sem_inventar_coordenadas():
    for q in ('maternidade éster safra', 'MATERNIDADE ESTHER SAFRA', 'maternidade Einstein'):
        r=buscar_acessos(q)
        assert len(r)==1 and r[0]['id']=='einstein_morumbi_maternidade_d'
        assert '701' in r[0]['endereco']
        assert 'lat' not in r[0] and r[0]['coordenada_porta_confirmada'] is False


def test_hospital_tem_acessos_distintos_e_termos_nao_relacionados_nao_casam():
    r=buscar_acessos('Einstein Morumbi')
    assert len(r)==2 and len({i['endereco'] for i in r})==2
    assert buscar_acessos('Maternidade Outro Hospital')==[]
    assert buscar_acessos('Safra banco')==[]
    assert buscar_acessos('')==[]


def test_catalogo_aparece_sem_retorno_do_mapa(monkeypatch):
    monkeypatch.setattr(api,'_buscar_cache',lambda _: [])
    r=api.sugestoes('Maternidade Ester Safra')
    assert len(r['acessos'])==1 and r['resultados']==[]
    assert not any(q.startswith('Rua ') for q in api._consultas_endereco('Maternidade Ester Safra'))


def test_catalogo_preservado_quando_provedor_falha(monkeypatch):
    def falhar(_): raise HTTPException(503,'Indisponível')
    monkeypatch.setattr(api,'_buscar_cache',falhar)
    r=api.sugestoes('Einstein Morumbi')
    assert len(r['acessos'])==2 and not r['resultados']


def test_bloco_por_ditado_e_numero():
    for q in ("saída do bloco D do Einstein", "Av. Albert Einstein, 701", "Maternidade Esther Safra Bloco D"):
        assert [a["id"] for a in buscar_acessos(q)] == ["einstein_morumbi_maternidade_d"]
    assert not buscar_acessos("hospital")


def test_portas_de_outro_estabelecimento(monkeypatch):
    def porta(ref, tipo):
        return {"properties": {"osm_key": "entrance", "osm_value": tipo, "ref": ref,
                               "street": "Rua Exemplo", "housenumber": "10"},
                "geometry": {"coordinates": [-46.6, -23.5]}}
    monkeypatch.setattr(api, "_json_http", lambda _: {"features": [
        porta("A", "main"), porta("B", "yes"), porta("C", "service")]})
    monkeypatch.setattr(api, "_consultas_endereco", lambda _: ["Exemplo"])
    res = api._buscar_cache.__wrapped__("Exemplo")
    assert [p["nome"] for p in res] == ["Entrada principal A, Rua Exemplo, 10", "Entrada B, Rua Exemplo, 10"]


def test_referencia_de_estabelecimento():
    from backend.src.entradas_mapa import referencia_local
    for tipo in ("W", "R", "N"):
        for chave in ("amenity", "shop", "railway", "building", "highway"):
            ref = referencia_local(dict(osm_type=tipo, osm_id=123, osm_key=chave))
            assert ref == (tipo + "123" if tipo != "N" and chave != "highway" else None)


def test_entradas_consultam_apenas_contorno(monkeypatch):
    from backend.src import entradas_mapa as mapa
    from urllib.parse import parse_qs, urlsplit
    consultas = []

    def http(url):
        consultas.append(parse_qs(urlsplit(url).query)["data"][0])
        return {"elements": []}

    for ref in ("W321", "R654"):
        monkeypatch.setattr(mapa, "_ultima", -10)
        assert mapa.consultar(ref, http) == []
        assert mapa.consultar(ref, http) == []
    assert len(consultas) == 2
    assert "way(321);" in consultas[0]
    assert 'rel(654)["type"="multipolygon"];way(r:"outer");' in consultas[1]
    assert all('node(w)["entrance"]' in q and "around" not in q for q in consultas)


def test_restritas_omitidas_e_portoes_distintos():
    from backend.src.entradas_mapa import extrair
    def porta(i, **tags):
        return dict(type="node", id=i, lat=-23.5, lon=-46.6-i/1000, tags={"entrance": "yes", **tags})
    res = extrair({"elements": [porta(1), porta(2), porta(2), porta(3, entrance="main"),
          porta(4, access="private"), porta(5, entrance="exit"), porta(6, locked="yes"),
          porta(7, foot="no"), porta(8, entrance="emergency"), porta(9, entrance="service"),
          porta(10, access="no"), porta(11, entrance="no"), porta(12, entrance="staff"),
          porta(13, **{"access:conditional": "no @ night"}), {}, None]})
    assert [e["id"] for e in res] == [3, 1, 2]
    assert res[1]["nome"] != res[2]["nome"]


def test_erro_parcial_e_referencia_invalida():
    import pytest
    from fastapi.testclient import TestClient
    from backend.src.api import app
    from backend.src.entradas_mapa import extrair
    with pytest.raises(HTTPException):
        extrair({"remark": "timeout", "elements": []})
    assert TestClient(app).get("/enderecos/entradas", params={"ref":"W12;out;"}).status_code == 422


def test_acessos_documentados_por_objeto_sem_confundir_unidades(monkeypatch):
    monkeypatch.setattr(api, "_buscar_cache", lambda _: [
        {"ref_entradas": "W75490092"}, {"ref_entradas": "R75490092"}, {"ref_entradas": "W123"}])
    a, b, c = api.sugestoes("Hospital")["resultados"]
    assert len(a["acessos_documentados"]) == 2
    assert "acessos_documentados" not in b and "acessos_documentados" not in c


def test_numero_compartilhado_nao_confirma_porta(monkeypatch):
    monkeypatch.setattr(api, "_buscar_cache", lambda _: [
        {"numero": "627/701"}, {"numero": "1701"}, {"numero": "627/7010"}, {"numero": "701"}])
    a, b, c, d = api.sugestoes("Avenida Albert Einstein, 701, Morumbi, São Paulo")["resultados"]
    assert a["numero_compartilhado"] and not a["numero_confirmado"]
    assert "aproximado" in a["aviso_numero"]
    assert not b.get("numero_compartilhado") and not c.get("numero_compartilhado")
    assert d["numero_confirmado"] and d["aviso_numero"] is None


def test_portao_no_contorno_respeita_restricoes():
    from backend.src.entradas_mapa import extrair
    itens = [dict(type="node", id=i, lat=-23.5, lon=-46.6, tags={"barrier":"gate", **t})
             for i, t in enumerate([{}, {"entrance":"exit"}, {"access":"private"}, {"foot":"no"}])]
    entradas = extrair({"elements": itens})
    assert len(entradas) == 1 and entradas[0]["nome"].startswith("Portão")
