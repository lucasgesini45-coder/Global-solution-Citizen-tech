/** Exportação documental da alternativa exibida; não aprova acessibilidade. */
export function prepararExportacao<T extends { alternativas?: unknown; aviso_alternativas?: unknown }>(
  resultado: T, alternativa: number, recebidoEm: string | null,
) {
  const { alternativas: _alternativas, aviso_alternativas: _aviso, ...rota } = resultado;
  return {
    versao_esquema: '1.0',
    tipo_documento: 'TRAJETO_PARA_AVALIACAO',
    exportado_em: new Date().toISOString(),
    resposta_recebida_em: recebidoEm,
    alternativa_selecionada: alternativa,
    uso_operacional_autorizado: false,
    ordem_coordenadas: ['latitude', 'longitude'],
    rota,
    limitacoes: [
      'Cópia da alternativa exibida. Não é evidência de condição física ou aprovação de acessibilidade.',
      'Datas de exportação e recebimento não são a data da viagem nem a atualização da fonte.',
      'Preserva os campos recebidos; identificadores de parada, operador ou viagem ausentes não são inventados.',
      'O traçado pode ser parcial. Confira os avisos do provedor e os acessos antes de associar evidências.',
    ],
  };
}

export function baixarTrajeto(documento: ReturnType<typeof prepararExportacao>) {
  const blob = new Blob([JSON.stringify(documento, null, 2)], { type: 'application/json;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = `rotaviva_trajeto_rota${documento.alternativa_selecionada}_${documento.exportado_em.replace(/[:.]/g, '-')}.json`;
  document.body.appendChild(link);
  try { link.click(); }
  finally {
    link.remove();
    // Safari precisa de tempo para consumir a URL antes de liberá-la.
    setTimeout(() => URL.revokeObjectURL(url), 60_000);
  }
}
