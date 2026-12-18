import {test,expect} from '@playwright/test';
import {textoTrocas} from '../../utils/trocasTrajeto';
test('caminhada e transporte único',()=>{
 expect(textoTrocas([{modal:'WALK'}])).toBe('Trajeto somente a pé');
 expect(textoTrocas([{modal:'WALK'},{modal:'BUS'},{modal:'WALK'}])).toBe('Sem troca de transporte prevista');
});
test('trocas e continuação no mesmo veículo',()=>{
 expect(textoTrocas([{modal:'BUS'},{modal:'WALK'},{modal:'SUBWAY'}])).toBe('1 troca de transporte prevista');
 const t={modal:'BUS',metadados_provedor:{tripId:'a'}};
 expect(textoTrocas([t,t])).toBe('Sem troca de transporte prevista');
 expect(textoTrocas([t,{modal:'WALK'},t])).toBe('1 troca de transporte prevista');
});
test('ausência ou modalidade desconhecida não vira zero',()=>{
 for(const t of [undefined,[],[{modal:'UNKNOWN'}]])expect(textoTrocas(t)).toContain('informação a conferir');
});
