import React from "react";
import { StyleSheet, View } from "react-native";
import Pressable from "./ControlePressionavel";
import { cores, horarioBR, moedaBR, Text } from "./tema";

export type CriterioComparacao =
  | "mais_rapido"
  | "mais_economico"
  | "menos_caminhada"
  | "menos_baldeacoes";

export type AlternativaResumo = {
  tempo_min: number;
  duracao_segundos?: number;
  tarifa_centavos: number | null;
  tarifa?: { status: string } | null;
  modal?: string;
  caminhada_m?: number | null;
  baldeacoes?: number | null;
  partida?: string | null;
  chegada?: string | null;
  classificacoes?: string[];
};

const FILTROS: readonly [CriterioComparacao, string][] = [
  ["mais_rapido", "Mais rápido"],
  ["mais_economico", "Menor tarifa confirmada"],
  ["menos_caminhada", "Menos caminhada"],
  ["menos_baldeacoes", "Menos baldeações"],
];

function tarifaConfirmada(r: AlternativaResumo): boolean {
  return (
    Number.isFinite(r.tarifa_centavos) &&
    (r.tarifa_centavos ?? -1) >= 0 &&
    (r.tarifa?.status === "confirmada" ||
      (!r.tarifa && r.modal === "ape" && r.tarifa_centavos === 0))
  );
}

function textoTarifa(r: AlternativaResumo): string {
  if (tarifaConfirmada(r)) {
    return r.tarifa_centavos === 0 ? "Gratuito" : moedaBR(r.tarifa_centavos!);
  }
  return r.tarifa?.status === "parcial"
    ? "Tarifa parcial / condicionada"
    : "Tarifa não confirmada";
}

function valorComparacao(
  r: AlternativaResumo,
  filtro: CriterioComparacao
): number | null {
  if (filtro === "mais_economico") {
    return tarifaConfirmada(r) ? r.tarifa_centavos : null;
  }
  if (filtro === "menos_caminhada") {
    return r.caminhada_m ?? null;
  }
  if (filtro === "menos_baldeacoes") {
    return r.baldeacoes ?? null;
  }
  return r.duracao_segundos ?? r.tempo_min * 60;
}

function formatarDiferenca(
  filtro: CriterioComparacao,
  valor: number,
  menor: number
): string | null {
  const diff = valor - menor;
  if (diff <= 0) return null;
  if (filtro === "mais_economico") {
    return "+" + moedaBR(diff);
  }
  if (filtro === "menos_caminhada") {
    const metros = Math.round(diff);
    return metros > 0 ? `+${metros} m` : null;
  }
  if (filtro === "menos_baldeacoes") {
    const qtd = Math.round(diff);
    if (qtd <= 0) return null;
    return qtd === 1 ? "+1 baldeação" : `+${qtd} baldeações`;
  }
  const minutos = Math.round(diff / 60);
  return minutos > 0 ? `+${minutos} min` : null;
}

type Props<T extends AlternativaResumo> = {
  alternativas: T[];
  selecionada: number;
  filtro: CriterioComparacao;
  todasAlternativas: boolean;
  onMudarFiltro: (filtro: CriterioComparacao) => void;
  onToggleTodas: () => void;
  onSelecionar: (rota: T, indiceOriginal: number) => void;
  estilosFiltro?: {
    item: object;
    ativo: object;
    texto: object;
    toggle: object;
    toggleTexto: object;
  };
};

export default function ComparacaoAlternativas<T extends AlternativaResumo>({
  alternativas,
  selecionada,
  filtro,
  todasAlternativas,
  onMudarFiltro,
  onToggleTodas,
  onSelecionar,
  estilosFiltro,
}: Props<T>) {
  if (!alternativas.length) return null;

  const ordenadas = [...alternativas].sort((a, b) => {
    const x = valorComparacao(a, filtro);
    const y = valorComparacao(b, filtro);
    if (x == null) return y == null ? 0 : 1;
    if (y == null) return -1;
    if (x !== y) return x - y;
    const da = a.duracao_segundos ?? a.tempo_min * 60;
    const db = b.duracao_segundos ?? b.tempo_min * 60;
    return da - db;
  });

  const valoresDisponiveis = alternativas
    .map((r) => valorComparacao(r, filtro))
    .filter((v): v is number => v !== null);
  const comDadoCount = valoresDisponiveis.length;
  const menorValor =
    valoresDisponiveis.length > 0 ? Math.min(...valoresDisponiveis) : null;

  const visiveis = todasAlternativas ? ordenadas : ordenadas.slice(0, 3);

  return (
    <View style={s.container}>
      <View style={s.filtros}>
        {FILTROS.map(([id, nome]) => (
          <Pressable
            key={id}
            accessibilityRole="button"
            accessibilityState={{ selected: filtro === id }}
            onPress={() => onMudarFiltro(id)}
            style={[
              estilosFiltro?.item ?? s.filtroItem,
              filtro === id && (estilosFiltro?.ativo ?? s.filtroAtivo),
            ]}
          >
            <Text style={estilosFiltro?.texto ?? s.filtroTexto}>{nome}</Text>
          </Pressable>
        ))}
      </View>

      <Text style={s.disponiveis}>
        {comDadoCount} de {alternativas.length} alternativas com dado disponível neste critério
      </Text>

      {visiveis.map((rota) => {
        const indiceOriginal = alternativas.indexOf(rota);
        const ativa = selecionada === indiceOriginal;
        const valor = valorComparacao(rota, filtro);
        const diferenca =
          valor !== null && menorValor !== null
            ? formatarDiferenca(filtro, valor, menorValor)
            : null;
        return (
          <Pressable
            key={indiceOriginal}
            accessibilityRole="button"
            accessibilityState={{ selected: ativa }}
            onPress={() => onSelecionar(rota, indiceOriginal)}
            style={[s.card, ativa && s.cardAtivo]}
          >
            <View style={s.cardTopo}>
              <Text style={s.cardTitulo}>
                Alternativa {indiceOriginal + 1} · {rota.tempo_min} min
              </Text>
              {diferenca && <Text style={s.diferenca}>{diferenca}</Text>}
            </View>
            <Text style={s.cardMeta}>
              {textoTarifa(rota)} ·{" "}
              {rota.caminhada_m == null
                ? "Caminhada não informada"
                : `${rota.caminhada_m} m a pé`}{" "}
              ·{" "}
              {rota.baldeacoes == null
                ? "Baldeações não informadas"
                : `${rota.baldeacoes} baldeação(ões)`}
            </Text>
            <Text style={s.cardHorario}>
              Partida: {horarioBR(rota.partida)} · Chegada:{" "}
              {horarioBR(rota.chegada)}
            </Text>
            {(rota.classificacoes || []).includes(filtro) && (
              <Text style={s.melhor}>
                Melhor neste critério entre opções com dados disponíveis
              </Text>
            )}
          </Pressable>
        );
      })}

      {ordenadas.length > 3 && (
        <Pressable
          accessibilityRole="button"
          accessibilityState={{ expanded: todasAlternativas }}
          onPress={onToggleTodas}
          style={estilosFiltro?.toggle ?? s.toggle}
        >
          <Text style={estilosFiltro?.toggleTexto ?? s.toggleTexto}>
            {todasAlternativas
              ? "Mostrar menos alternativas"
              : "Ver todas as " + ordenadas.length + " alternativas"}
          </Text>
        </Pressable>
      )}

      {!ordenadas.some((r) => (r.classificacoes || []).includes(filtro)) && (
        <Text style={s.semConfirmacao}>
          Não há dados confirmados para comparar este critério.
        </Text>
      )}
    </View>
  );
}

const s = StyleSheet.create({
  container: { gap: 8, marginBottom: 12 },
  filtros: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  filtroItem: {
    borderRadius: 10,
    borderWidth: 1,
    borderColor: cores.borda,
    backgroundColor: cores.fundoCampo,
    paddingVertical: 7,
    paddingHorizontal: 10,
  },
  filtroAtivo: {
    borderColor: cores.acao,
    backgroundColor: cores.fundoSelecionado,
  },
  filtroTexto: { fontSize: 12, color: cores.textoPrincipal, fontWeight: "600" },
  disponiveis: { fontSize: 11, color: cores.textoSecundario },
  card: {
    borderWidth: 1,
    borderColor: cores.borda,
    backgroundColor: cores.cartaoFundo,
    borderRadius: 10,
    padding: 10,
    gap: 2,
  },
  cardAtivo: {
    borderColor: cores.acao,
    backgroundColor: cores.fundoSelecionado,
  },
  cardTopo: {
    flexDirection: "row",
    flexWrap: "wrap",
    justifyContent: "space-between",
    alignItems: "center",
    gap: 6,
  },
  cardTitulo: { fontWeight: "700", color: cores.textoPrincipal },
  diferenca: { fontSize: 12, fontWeight: "700", color: cores.acao },
  cardMeta: { fontSize: 12, color: cores.textoSecundario },
  cardHorario: { fontSize: 11, color: cores.textoSecundario },
  melhor: { fontSize: 11, color: cores.acao },
  toggle: { paddingVertical: 6 },
  toggleTexto: { fontSize: 12, color: cores.acao, fontWeight: "600" },
  semConfirmacao: { fontSize: 11, color: cores.aviso },
});
