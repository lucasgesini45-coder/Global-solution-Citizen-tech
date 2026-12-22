import React from "react";
import { StyleSheet, View } from "react-native";
import { Ionicons } from "@expo/vector-icons";
import { cores, Text } from "./tema";

export type TransferenciaDetalhe = {
  desembarque: string | null;
  embarque: string | null;
  linha_anterior: string | null;
  linha_seguinte: string | null;
  intervalo_segundos: number | null;
  caminhada_segundos?: number | null;
  margem_segundos?: number | null;
  situacao?: string;
};

const ROTULOS_SITUACAO: Record<string, { texto: string; icone: "checkmark-circle-outline" | "alert-circle-outline" | "close-circle-outline" | "help-circle-outline"; cor: string }> = {
  compativel: { texto: "Compatível", icone: "checkmark-circle-outline", cor: cores.acao },
  apertada: { texto: "Apertada", icone: "alert-circle-outline", cor: cores.aviso },
  incompativel: { texto: "Incompatível", icone: "close-circle-outline", cor: cores.aviso },
  nao_verificada: { texto: "Não verificada", icone: "help-circle-outline", cor: cores.textoSecundario },
};

function formatarMinutos(segundos?: number | null): string {
  if (segundos == null || !Number.isFinite(segundos)) return "não informado";
  return `${Math.round(segundos / 60)} min`;
}

export default function Baldeacoes({
  transferencias,
}: {
  transferencias?: TransferenciaDetalhe[] | null;
}) {
  if (!transferencias || transferencias.length === 0) {
    return null;
  }

  return (
    <View style={s.container}>
      <Text style={s.titulo}>Baldeações</Text>
      {transferencias.map((t, i) => {
        const meta =
          ROTULOS_SITUACAO[t.situacao ?? "nao_verificada"] ??
          ROTULOS_SITUACAO.nao_verificada;
        return (
          <View key={i} style={s.card}>
            <View style={s.topo}>
              <Text style={s.linhas}>
                Baldeação {i + 1}: {t.linha_anterior || "não informado"} →{" "}
                {t.linha_seguinte || "não informado"}
              </Text>
              <View style={s.situacaoBadge}>
                <Ionicons name={meta.icone} size={14} color={meta.cor} />
                <Text style={[s.situacaoTexto, { color: meta.cor }]}>
                  {meta.texto}
                </Text>
              </View>
            </View>
            <Text style={s.detalhe}>
              Desembarque: {t.desembarque || "não informado"} · Embarque:{" "}
              {t.embarque || "não informado"}
            </Text>
            <Text style={s.detalhe}>
              Intervalo: {formatarMinutos(t.intervalo_segundos)} · Caminhada:{" "}
              {formatarMinutos(t.caminhada_segundos)} · Margem:{" "}
              {formatarMinutos(t.margem_segundos)}
            </Text>
          </View>
        );
      })}
    </View>
  );
}

const s = StyleSheet.create({
  container: { marginTop: 8, gap: 6 },
  titulo: { fontSize: 12, fontWeight: "700", color: cores.textoPrincipal },
  card: {
    borderWidth: 1,
    borderColor: cores.borda,
    backgroundColor: cores.cartaoFundo,
    borderRadius: cores.cartaoRaio,
    padding: 10,
    gap: 4,
  },
  topo: {
    flexDirection: "row",
    flexWrap: "wrap",
    justifyContent: "space-between",
    alignItems: "center",
    gap: 6,
  },
  linhas: {
    fontSize: 12,
    fontWeight: "600",
    color: cores.textoPrincipal,
    flexShrink: 1,
  },
  situacaoBadge: {
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
    paddingVertical: 2,
    paddingHorizontal: 7,
    borderRadius: 8,
    backgroundColor: cores.fundoCampo,
  },
  situacaoTexto: { fontSize: 11, fontWeight: "700" },
  detalhe: { fontSize: 11, color: cores.textoSecundario },
});
