export type PontoSelecionado = {
  nome: string; lat: number; lon: number; fonte: string;
  numero?: string | null; numero_solicitado?: string | null; numero_confirmado?: boolean;
  entrada_mapa?: boolean; aviso_numero?: string | null; aviso_localizacao?: string;
  acesso_documentado?: {id:string;nome:string;endereco:string;detalhe:string;fonte:string;aviso:string};
};
export type ContextoSelecao = {origem: PontoSelecionado | null; destino: PontoSelecionado | null};

export function copiarSelecao(contexto: ContextoSelecao | null) {
  const copiar = (p: PontoSelecionado | null) => p ? {
    nome:p.nome, lat:p.lat, lon:p.lon, fonte:p.fonte,
    numero:p.numero ?? null, numero_solicitado:p.numero_solicitado ?? null,
    numero_confirmado:p.numero_confirmado ?? false, entrada_mapa:p.entrada_mapa ?? false,
    aviso_numero:p.aviso_numero ?? null, aviso_localizacao:p.aviso_localizacao ?? null,
    acesso_documentado:p.acesso_documentado ? {
      id:p.acesso_documentado.id, nome:p.acesso_documentado.nome,
      endereco:p.acesso_documentado.endereco, detalhe:p.acesso_documentado.detalhe,
      fonte:p.acesso_documentado.fonte, aviso:p.acesso_documentado.aviso,
    } : null,
  } : null;
  return contexto ? {origem:copiar(contexto.origem), destino:copiar(contexto.destino)} : null;
}

/** Exportação documental da alternativa exibida; não aprova acessibilidade. */
export function prepararExportacao<T extends { alternativas?: unknown; aviso_alternativas?: unknown }>(
  resultado: T, alternativa: number, recebidoEm: string | null, contexto: ContextoSelecao | null = null,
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
    contexto_selecao: copiarSelecao(contexto),
    rota,
    limitacoes: [
      'Endereços e acessos selecionados são contexto da consulta, não confirmação da porta ou de acessibilidade.',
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
