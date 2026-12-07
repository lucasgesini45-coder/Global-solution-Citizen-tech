from backend.tests.verificar_cobertura import MODULOS, verificar

def test_meta_por_modulo_sem_arredondamento():
    rel={"files":{p:{"summary":{"num_statements":1000,"covered_lines":850}} for p in MODULOS}}
    assert verificar(rel)==[]
    rel["files"][MODULOS[0]]["summary"]["covered_lines"]=849
    assert verificar(rel)==[MODULOS[0]]
    del rel["files"][MODULOS[1]]
    assert verificar(rel)==list(MODULOS[:2])
