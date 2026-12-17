import {test,expect} from '@playwright/test';
import {compararRotas} from '../../utils/compararRotas';
const rota=(tempo_min:number,caminhada_m:number|null,comum:number|null,dinheiro:number)=>({tempo_min,caminhada_m,estimativa_tarifa:{status:'estimativa',cenarios:[...(comum===null?[]:[{pagamento:'Bilhete Único comum',centavos:comum}]),{pagamento:'Dinheiro',centavos:dinheiro}]}});
test('vantagens independentes e empates por pagamento',()=>{
 const r=compararRotas([rota(20,800,530,1060),rota(30,300,530,530),rota(40,600,1060,1590)]);
 expect(r.destaques[0]).toContain('Mais rápida · tempo estimado');
 expect(r.destaques[0]).toContain('Menor custo estimado · Bilhete Único comum (empate)');
 expect(r.destaques[1]).toContain('Menos caminhada');
 expect(r.destaques[1]).toContain('Menor custo estimado · Dinheiro');
 expect(r.avisos).toEqual([]);
});
test('ausência não é zero e não gera vencedor de custo incompleto',()=>{
 const r=compararRotas([rota(20,null,null,1060),rota(30,0,530,0)]);
 expect(r.destaques.flat().some(d=>d.includes('Bilhete Único'))).toBe(false);
 expect(r.destaques.flat().some(d=>d.includes('Menos caminhada'))).toBe(false);
 expect(r.destaques[1]).toContain('Menor custo estimado · Dinheiro');
 expect(r.avisos).toHaveLength(2);
});
test('uma opção não declara superioridade e não altera entrada',()=>{
 const rs=[rota(20,100,530,530)]; const original=JSON.stringify(rs);
 expect(compararRotas(rs).destaques).toEqual([[]]);
 expect(JSON.stringify(rs)).toBe(original);
 expect(compararRotas([]).destaques).toEqual([]);
});
test('valores inválidos e estimativa indisponível não são comparados',()=>{
 const rs=[rota(NaN,-1,530,530),rota(20,300,530,530)];
 rs[0].estimativa_tarifa.status='indisponivel';
 expect(compararRotas(rs).destaques).toEqual([[],[]]);
});
