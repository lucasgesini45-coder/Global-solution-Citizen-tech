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
