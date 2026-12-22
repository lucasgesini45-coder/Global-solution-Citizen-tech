import React, { useEffect, useRef, useState } from "react";
import { ActivityIndicator, StyleSheet, View } from "react-native";
import { Ionicons } from "@expo/vector-icons";
import Pressable from "./ControlePressionavel";
import { cores, Text } from "./tema";

type SistemaCobertura = {
  sistema?: string | null;
  status?: string | null;
  validade_inicio?: string | null;
  validade_fim?: string | null;
  importado_em?: string | null;
  motivos?: string[] | null;
};

type RespostaCobertura = {
  status?: string;
  sistemas?: SistemaCobertura[];
  transitous?: { status?: string; aviso?: string | null } | null;
  aviso?: string | null;
};

const ROTULOS_STATUS: Record<string, string> = {
  disponivel: "disponível",
  desatualizada: "desatualizada",
  parcial: "parcial",
  indisponivel: "indisponível",
};

export default function CoberturaDados({ api }: { api: string }) {
  const [aberto, setAberto] = useState(false);
  const [carregando, setCarregando] = useState(false);
  const [erro, setErro] = useState("");
  const [dados, setDados] = useState<RespostaCobertura | null>(null);
  const [tentativa, setTentativa] = useState(0);
  const controllerRef = useRef<AbortController | null>(null);

  useEffect(() => {
    return () => {
      controllerRef.current?.abort();
    };
  }, []);

  useEffect(() => {
    if (!aberto || dados !== null) {
      return;
    }
    const controller = new AbortController();
    controllerRef.current = controller;
    setCarregando(true);
    setErro("");

    fetch(`${api}/api/transport/data-status`, { signal: controller.signal })
      .then(async (res) => {
        const json = (await res.json().catch(() => null)) as
          | (RespostaCobertura & { detail?: string })
          | null;
        if (!res.ok || !json || !Array.isArray(json.sistemas)) {
          throw new Error(
            typeof json?.detail === "string"
              ? json.detail
              : "Não foi possível consultar a situação da base GTFS local."
          );
        }
        if (!controller.signal.aborted) {
          setDados(json);
        }
      })
      .catch((e: unknown) => {
        if (controller.signal.aborted) return;
        setErro(
          e instanceof Error
            ? e.message
            : "Não foi possível consultar a situação da base GTFS local."
        );
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setCarregando(false);
        }
      });

    return () => {
      controller.abort();
    };
  }, [aberto, api, dados, tentativa]);

  return (
    <View style={s.container}>
      <Pressable
        accessibilityRole="button"
        accessibilityState={{ expanded: aberto }}
        onPress={() => setAberto((v) => !v)}
        style={s.cabecalho}
      >
        <View style={s.tituloLinha}>
          <Ionicons name="server-outline" size={18} color={cores.acao} />
          <Text style={s.titulo}>Situação da base GTFS local</Text>
        </View>
        <Ionicons
          name={aberto ? "chevron-up-outline" : "chevron-down-outline"}
          size={18}
          color={cores.textoSecundario}
        />
      </Pressable>

      {aberto && (
        <View style={s.conteudo}>
          {carregando && (
            <View style={s.estadoLinha}>
              <ActivityIndicator size="small" color={cores.acao} />
              <Text style={s.textoSecundario}>
                Consultando situação da base GTFS local...
              </Text>
            </View>
          )}

          {!carregando && !!erro && (
            <View style={s.erroBloco}>
              <Text style={s.erroTexto} accessibilityRole="alert">
                {erro}
              </Text>
              <Pressable
                accessibilityRole="button"
                onPress={() => {
                  setDados(null);
                  setTentativa((t) => t + 1);
                }}
                style={s.botaoTentar}
              >
                <Ionicons name="refresh-outline" size={16} color={cores.acao} />
                <Text style={s.botaoTentarTexto}>Tentar novamente</Text>
              </Pressable>
            </View>
          )}

          {!carregando && !erro && dados && (
            <View style={s.lista}>
              {(dados.sistemas || []).map((item, idx) => {
                const statusTexto = item.status
                  ? ROTULOS_STATUS[item.status] ?? item.status
                  : "não informado";
                const validade =
                  item.validade_inicio && item.validade_fim
                    ? `${item.validade_inicio} a ${item.validade_fim}`
                    : "não informado";
                const motivos =
                  item.motivos && item.motivos.length > 0
                    ? item.motivos.join(" · ")
                    : "não informado";
                return (
                  <View key={`${item.sistema || "sistema"}-${idx}`} style={s.item}>
                    <View style={s.itemTopo}>
                      <Text style={s.itemNome}>
                        {item.sistema || "não informado"}
                      </Text>
                      <Text style={s.itemStatus}>Status: {statusTexto}</Text>
                    </View>
                    <Text style={s.itemDetalhe}>Validade: {validade}</Text>
                    <Text style={s.itemDetalhe}>
                      Importado em: {item.importado_em || "não informado"}
                    </Text>
                    <Text style={s.itemDetalhe}>Motivos: {motivos}</Text>
                  </View>
                );
              })}

              <View style={s.avisos}>
                <Text style={s.avisoTexto}>
                  Aviso geral: {dados.aviso || "não informado"}
                </Text>
                <Text style={s.avisoTexto}>
                  Transitous: {dados.transitous?.aviso || "não informado"}
                </Text>
              </View>
            </View>
          )}
        </View>
      )}
    </View>
  );
}

const s = StyleSheet.create({
  container: {
    marginTop: 12,
    borderWidth: 1,
    borderColor: cores.borda,
    backgroundColor: cores.cartaoFundo,
    borderRadius: cores.cartaoRaio,
    padding: 14,
    gap: 10,
  },
  cabecalho: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 8,
  },
  tituloLinha: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    flexShrink: 1,
  },
  titulo: {
    fontSize: 14,
    fontWeight: "700",
    color: cores.textoPrincipal,
    flexShrink: 1,
  },
  conteudo: { gap: 10 },
  estadoLinha: { flexDirection: "row", alignItems: "center", gap: 8 },
  textoSecundario: { fontSize: 12, color: cores.textoSecundario },
  erroBloco: { gap: 8 },
  erroTexto: { fontSize: 12, color: cores.aviso },
  botaoTentar: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    alignSelf: "flex-start",
    borderWidth: 1,
    borderColor: cores.acao,
    backgroundColor: cores.fundoSelecionado,
    borderRadius: 10,
    paddingVertical: 7,
    paddingHorizontal: 12,
  },
  botaoTentarTexto: { fontSize: 12, fontWeight: "600", color: cores.acao },
  lista: { gap: 8 },
  item: {
    borderWidth: 1,
    borderColor: cores.borda,
    backgroundColor: cores.fundoCampo,
    borderRadius: 10,
    padding: 10,
    gap: 3,
  },
  itemTopo: {
    flexDirection: "row",
    flexWrap: "wrap",
    justifyContent: "space-between",
    gap: 6,
  },
  itemNome: { fontSize: 13, fontWeight: "700", color: cores.textoPrincipal },
  itemStatus: { fontSize: 12, fontWeight: "600", color: cores.textoSecundario },
  itemDetalhe: { fontSize: 11, color: cores.textoSecundario },
  avisos: { gap: 4, paddingTop: 4 },
  avisoTexto: { fontSize: 11, color: cores.textoSecundario, lineHeight: 16 },
});
