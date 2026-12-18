type Etapa = {modal: string; metadados_provedor?: {tripId?: string}};
const transportes = new Set(['BUS','SUBWAY','SUBURBAN','REGIONAL_RAIL','RAIL','TRAM','METRO','FERRY','CABLE_CAR','FUNICULAR']);
export function textoTrocas(trechos?: Etapa[]): string {
  if (!trechos?.length || trechos.some(t => t.modal !== 'WALK' && !transportes.has(t.modal)))
    return 'Trocas de transporte: informação a conferir';
  let embarques = 0;
  let anterior: Etapa | undefined;
  for (const t of trechos) {
    if (t.modal === 'WALK') { anterior = undefined; continue; }
    const mesmoVeiculo = !!t.metadados_provedor?.tripId && t.metadados_provedor.tripId === anterior?.metadados_provedor?.tripId;
    if (!mesmoVeiculo) embarques++;
    anterior = t;
  }
  if (!embarques) return 'Trajeto somente a pé';
  if (embarques === 1) return 'Sem troca de transporte prevista';
  return `${embarques - 1} ${embarques === 2 ? 'troca de transporte prevista' : 'trocas de transporte previstas'}`;
}
