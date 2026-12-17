type RotaComparavel = {
  tempo_min: number;
  caminhada_m?: number | null;
  estimativa_tarifa?: {status: string; cenarios: {pagamento: string; centavos: number}[]};
};
const valido = (n: unknown): n is number => typeof n === 'number' && Number.isFinite(n) && n >= 0;

// Compara somente o conjunto exibido e cenários de pagamento equivalentes.
// Dados ausentes não valem zero. Todos os empates recebem o destaque.
export function compararRotas(rotas: RotaComparavel[]) {
  const destaques: string[][] = rotas.map(() => []);
  const avisos: string[] = [];
  if (rotas.length < 2) return {destaques, avisos};
  function comparar(valores: (number | null | undefined)[], titulo: string, pendencia: string) {
    if (!valores.every(valido)) { avisos.push(pendencia); return; }
    const menor = Math.min(...valores as number[]);
    const empatados = valores.filter(v => v === menor).length > 1;
    valores.forEach((valor, i) => {
      if (valor === menor) destaques[i].push(titulo + (empatados ? ' (empate)' : ''));
    });
  }
  comparar(rotas.map(r => r.tempo_min), 'Mais rápida · tempo estimado', 'Tempo incompleto: comparação indisponível.');
  comparar(rotas.map(r => r.caminhada_m), 'Menos caminhada', 'Distância a pé incompleta: comparação indisponível.');
  const pagamentos = [...new Set(rotas.flatMap(r => r.estimativa_tarifa?.status === 'estimativa'
    ? r.estimativa_tarifa.cenarios.map(c => c.pagamento) : []))];
  if (!pagamentos.length) avisos.push('Sem custos comparáveis por forma de pagamento.');
  for (const pagamento of pagamentos) {
    comparar(rotas.map(r => {
      const cenarios = r.estimativa_tarifa?.status === 'estimativa'
        ? r.estimativa_tarifa.cenarios.filter(c => c.pagamento === pagamento) : [];
      return cenarios.length === 1 && Number.isInteger(cenarios[0].centavos) ? cenarios[0].centavos : null;
    }), 'Menor custo estimado · ' + pagamento,
    'Custo incompleto para ' + pagamento + ': sem comparação entre todas as opções.');
  }
  return {destaques, avisos};
}
