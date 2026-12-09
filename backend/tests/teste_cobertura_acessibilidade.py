from copy import deepcopy
from dataclasses import replace
from datetime import date, datetime
import json
import unittest

from backend.src.cobertura_acessibilidade import diagnosticar_cobertura
from backend.src.rotas.contratos import Rota, Trecho, ACESS_COMPATIVEL, ACESS_INCOMPATIVEL, ACESS_NAO_VERIFICADA, ACESS_NAO_SOLICITADA


class TestesCoberturaAcessibilidade(unittest.TestCase):
    def setUp(self):
        self.trecho = Trecho(tipo='caminhada', inicio_s=0, fim_s=60, de='A', para='B',
                            geometria=[(-23.55,-46.63),(-23.56,-46.63)])
        self.rota = Rota(trechos=[self.trecho], saida_s=0, chegada_s=60)
        self.base = {'versao_esquema':'1.0','tipo_base':'SIMULADA','criterio':'PASSAGEM_SEM_DEGRAUS',
                     'registros':[{'id_trecho':'R1','descricao':'Trecho fictício','passagem_sem_degraus':True,
                                  'fonte':'Cenário fictício','data_verificacao':'2026-12-01','valido_ate':'2026-12-04'}]}
        self.associacoes = [(self.trecho, 'R1')]

    def avaliar(self, **kwargs):
        parametros = dict(rota=self.rota, base=self.base, associacoes=self.associacoes,
                          data_consulta=date(2026,12,4), permitir_simulada=True)
        parametros.update(kwargs)
        return diagnosticar_cobertura(**parametros)

    def motivo(self, **kwargs):
        return self.avaliar(**kwargs)['trechos'][0]['motivo']

    def test_fluxo_completo_ultimo_dia_e_json(self):
        r=self.avaliar()
        self.assertEqual(r['status_avaliacao_simulada'],ACESS_COMPATIVEL)
        self.assertEqual(r['trechos'][0]['fonte'],'Cenário fictício')
        self.assertEqual(r['resumo']['passagens_informadas'],1)
        self.assertFalse(r['uso_operacional_autorizado'])
        json.dumps(r,allow_nan=False)

    def test_barreira_prevalece_com_trecho_sem_associacao(self):
        self.base['registros'][0]['passagem_sem_degraus']=False
        self.rota.trechos.append(replace(self.trecho,de='X'))
        r=self.avaliar()
        self.assertEqual(r['status_avaliacao_simulada'],ACESS_INCOMPATIVEL)
        self.assertEqual(r['resumo']['barreiras_informadas'],1)
        self.assertEqual(r['resumo']['trechos_pendentes'],1)

    def test_barreira_vencida_nao_libera(self):
        self.base['registros'][0]['passagem_sem_degraus']=False
        r=self.avaliar(data_consulta=date(2026,12,5))
        self.assertEqual(r['trechos'][0]['motivo'],'INFORMACAO_VENCIDA')
        self.assertIsNone(r['trechos'][0]['passagem_sem_degraus'])
        self.assertEqual(r['status_avaliacao_simulada'],ACESS_NAO_VERIFICADA)
        self.assertEqual(r['trechos'][0]['fonte'],'Cenário fictício')

    def test_verificacao_futura(self):
        self.assertEqual(self.motivo(data_consulta=date(2026,11,30)),'VERIFICACAO_FUTURA')

    def test_sem_associacao(self):
        self.assertEqual(self.motivo(associacoes=[]),'SEM_ASSOCIACAO')

    def test_registro_inexistente(self):
        self.assertEqual(self.motivo(associacoes=[(self.trecho,'OUTRO')]),'TRECHO_NAO_ENCONTRADO')

    def test_sem_geometria(self):
        self.rota.trechos=[replace(self.trecho,geometria=[])]
        self.assertEqual(self.motivo(),'IDENTIFICACAO_INSUFICIENTE')

    def test_geometria_diferente_nao_aproveita_evidencia(self):
        self.rota.trechos=[replace(self.trecho,geometria=[(-23.55,-46.63),(-23.57,-46.63)])]
        self.assertEqual(self.motivo(),'SEM_ASSOCIACAO')

    def test_sentido_inverso_nao_aproveita_evidencia(self):
        self.rota.trechos=[replace(self.trecho,de='B',para='A',geometria=list(reversed(self.trecho.geometria)))]
        self.assertEqual(self.motivo(),'SEM_ASSOCIACAO')

    def test_informacao_ausente(self):
        self.base['registros'][0].update(passagem_sem_degraus=None,fonte=None,data_verificacao=None,valido_ate=None)
        self.assertEqual(self.motivo(),'INFORMACAO_AUSENTE')

    def test_requisito_adicional(self):
        r=self.avaliar(necessidades={'sem_degraus','piso_tatil'})
        self.assertEqual(r['status_avaliacao_simulada'],ACESS_NAO_VERIFICADA)
        self.assertEqual(r['requisitos_nao_avaliados'],['piso_tatil'])

    def test_sem_solicitacao(self):
        self.assertEqual(self.avaliar(necessidades=[])['status_avaliacao_simulada'],ACESS_NAO_SOLICITADA)

    def test_rota_vazia(self):
        self.rota.trechos=[]
        r=self.avaliar()
        self.assertEqual(r['resumo']['total_trechos'],0)
        self.assertEqual(r['status_avaliacao_simulada'],ACESS_NAO_VERIFICADA)

    def test_repeticao_conta_posicoes_na_rota(self):
        self.rota.trechos.append(deepcopy(self.trecho))
        r=self.avaliar()
        self.assertEqual([x['id_na_rota'] for x in r['trechos']],['T1','T2'])
        self.assertEqual(sum(r['resumo']['por_motivo'].values()),2)

    def test_nao_altera_entradas_ou_expoe_referencias(self):
        antes=deepcopy((self.rota,self.base,self.associacoes))
        r=self.avaliar()
        r['trechos'][0]['fonte']='Alteração externa'
        self.assertEqual((self.rota,self.base,self.associacoes),antes)

    def test_exige_autorizacao_explicita(self):
        for valor in (False,1,'sim',None):
            with self.subTest(valor=valor),self.assertRaises(ValueError):
                self.avaliar(permitir_simulada=valor)

    def test_base_real_nao_e_aceita_como_simulada(self):
        self.base['tipo_base']='REAL'
        with self.assertRaises(ValueError): self.avaliar()

    def test_associacao_duplicada(self):
        with self.assertRaises(ValueError): self.avaliar(associacoes=self.associacoes*2)

    def test_entradas_invalidas(self):
        for parametros in ({'rota':{}},{'data_consulta':'2026-12-04'},{'necessidades':'sem_degraus'}, {'necessidades':[None]}):
            with self.subTest(parametros=parametros),self.assertRaises(ValueError): self.avaliar(**parametros)

    def test_datetime(self):
        self.assertEqual(self.avaliar(data_consulta=datetime(2026,12,4,10))['data_consulta'],'2026-12-04')


if __name__=='__main__':
    unittest.main(verbosity=2)
