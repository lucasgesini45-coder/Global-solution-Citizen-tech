from copy import deepcopy
from datetime import date
import json
from pathlib import Path
import sys
import pytest
from backend.src.coleta_acessibilidade import avaliar_coleta, criar_modelo_coleta
from preparar_coleta_acessibilidade import main

DATA = date(2026,12,4)


def documento_completo():
    d=criar_modelo_coleta()
    d['registros'][0].update(id_evidencia='E1',id_trecho='T1',descricao_local='Acesso fictício A',
        escopo_observado='Segmento fictício A até B', referencia_fonte='Documento fictício de teste',
        responsavel_coleta='COLETOR_TESTE',responsavel_revisao='REVISOR_TESTE',
        justificativa_validade='Prazo exclusivamente simulado para teste',
        tipo_fonte='VISTORIA',condicao='SEM_DEGRAUS',data_observacao='2026-12-01',valido_ate='2026-12-04')
    return d


def test_modelo_vazio_lista_campos_sem_aprovar():
    r=avaliar_coleta(criar_modelo_coleta(),DATA)
    assert r['por_situacao']=={'PREENCHIMENTO_PENDENTE':1}
    assert 'referencia_fonte' in r['registros'][0]['campos_pendentes']
    assert not r['uso_operacional_autorizado']


def test_completo_ainda_depende_revisao_e_nao_muda_entrada():
    d=documento_completo(); antes=deepcopy(d)
    r=avaliar_coleta(d,DATA)
    assert r['por_situacao']=={'PENDENTE_REVISAO':1}
    assert not r['uso_operacional_autorizado']
    r['registros'][0]['campos_pendentes'].append('mudança externa')
    assert d==antes


@pytest.mark.parametrize('dia,situacao',[(date(2026,11,30),'DATA_FUTURA'),(date(2026,12,5),'INFORMACAO_VENCIDA')])
def test_datas(dia,situacao):
    assert avaliar_coleta(documento_completo(),dia)['registros'][0]['situacao']==situacao


def test_condicao_desconhecida():
    d=documento_completo();d['registros'][0]['condicao']='DESCONHECIDA'
    assert avaliar_coleta(d,DATA)['registros'][0]['situacao']=='CONDICAO_DESCONHECIDA'


def test_conflito_preserva_ambas_fontes():
    d=documento_completo();outro=deepcopy(d['registros'][0]);outro.update(id_evidencia='E2',condicao='COM_DEGRAUS')
    d['registros'].append(outro)
    r=avaliar_coleta(d,DATA)
    assert r['por_situacao']=={'CONFLITO_ENTRE_FONTES':2}
    assert {x['id_evidencia'] for x in r['registros']}=={'E1','E2'}


def test_fonte_vencida_nao_e_conflito_vigente():
    d=documento_completo();outro=deepcopy(d['registros'][0]);outro.update(id_evidencia='E2',condicao='COM_DEGRAUS',valido_ate='2026-12-03')
    d['registros'].append(outro)
    assert avaliar_coleta(d,DATA)['por_situacao']=={'PENDENTE_REVISAO':1,'INFORMACAO_VENCIDA':1}


def test_ids_evidencia_duplicados_rejeitados():
    d=documento_completo();d['registros']*=2
    with pytest.raises(ValueError): avaliar_coleta(d,DATA)


@pytest.mark.parametrize('campo,valor',[('condicao',True),('condicao','ACESSIVEL'),('tipo_fonte','IA'),('data_observacao','2026-02-30'),('valido_ate','2026-11-30'),('id_evidencia',' E1'),('responsavel_coleta',123)])
def test_valores_invalidos(campo,valor):
    d=documento_completo();d['registros'][0][campo]=valor
    with pytest.raises(ValueError): avaliar_coleta(d,DATA)


@pytest.mark.parametrize('doc',[None,{}, {'versao_esquema':'1.0','tipo_documento':'REAL'}, {'versao_esquema':'1.0','tipo_documento':'COLETA_PENDENTE','criterio':'PASSAGEM_SEM_DEGRAUS','registros':{}}])
def test_documentos_invalidos(doc):
    with pytest.raises(ValueError): avaliar_coleta(doc,DATA)


def test_vazio_nao_e_aprovacao():
    d=criar_modelo_coleta();d['registros']=[]
    r=avaliar_coleta(d,DATA)
    assert r['total_registros']==0 and not r['uso_operacional_autorizado']


def test_cli_cria_sem_sobrescrever_e_valida_somente_leitura(tmp_path,monkeypatch,capsys):
    monkeypatch.setattr(Path,'home',lambda:tmp_path)
    monkeypatch.setattr(sys,'argv',['preparar_coleta_acessibilidade.py'])
    main();main()
    arquivos=list((tmp_path/'Downloads/rotaviva_coleta').glob('*.json'))
    assert len(arquivos)==2
    capsys.readouterr()
    antes=arquivos[0].read_bytes()
    monkeypatch.setattr(sys,'argv',['preparar_coleta_acessibilidade.py','--validar',str(arquivos[0]),'--data','2026-12-04'])
    main()
    assert json.loads(capsys.readouterr().out)['por_situacao']=={'PREENCHIMENTO_PENDENTE':1}
    assert arquivos[0].read_bytes()==antes


def test_cli_arquivo_invalido(tmp_path,monkeypatch):
    p=tmp_path/'quebrado.json';p.write_text('{')
    monkeypatch.setattr(sys,'argv',['preparar_coleta_acessibilidade.py','--validar',str(p)])
    with pytest.raises(SystemExit) as e: main()
    assert e.value.code==2
