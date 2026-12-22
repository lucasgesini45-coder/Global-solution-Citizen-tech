import React from "react";
import { StyleSheet, TextInput, View } from "react-native";
import { Ionicons } from "@expo/vector-icons";
import Pressable from "./ControlePressionavel";
import { cores, fonteInterface, Text } from "./tema";

export type ModoPartida = "agora" | "agendar";
export type DiaPartida = "hoje" | "amanha";

export function dataSaoPauloISO(amanha = false): string {
  const agora = new Date();
  const base = new Date(agora.getTime() + (amanha ? 86_400_000 : 0));
  const partes = new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/Sao_Paulo",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(base);
  const ano = partes.find((p) => p.type === "year")?.value ?? "2026";
  const mes = partes.find((p) => p.type === "month")?.value ?? "01";
  const dia = partes.find((p) => p.type === "day")?.value ?? "01";
  return `${ano}-${mes}-${dia}`;
}

export function resolverPartida(
  modo: ModoPartida,
  dia: DiaPartida,
  hora: string
): { ok: true; partida?: string } | { ok: false; erro: string } {
  if (modo === "agora") {
    return { ok: true };
  }
  const limpo = hora.trim();
  if (!/^([01]\d|2[0-3]):([0-5]\d)$/.test(limpo)) {
    return {
      ok: false,
      erro: "Informe um horário válido no formato HH:MM (24 horas).",
    };
  }
  const dataISO = dataSaoPauloISO(dia === "amanha");
  const partidaISO = `${dataISO}T${limpo}:00-03:00`;
  if (Date.parse(partidaISO) < Date.now()) {
    return {
      ok: false,
      erro: "O horário agendado não pode estar no passado.",
    };
  }
  return { ok: true, partida: partidaISO };
}

type Props = {
  modo: ModoPartida;
  dia: DiaPartida;
  hora: string;
  desabilitado?: boolean;
  onMudarModo: (modo: ModoPartida) => void;
  onMudarDia: (dia: DiaPartida) => void;
  onMudarHora: (hora: string) => void;
  onInvalidarRota: () => void;
};

export default function SeletorPartida({
  modo,
  dia,
  hora,
  desabilitado,
  onMudarModo,
  onMudarDia,
  onMudarHora,
  onInvalidarRota,
}: Props) {
  const validacao =
    modo === "agendar" && hora.trim().length > 0
      ? resolverPartida(modo, dia, hora)
      : null;

  return (
    <View style={s.container}>
      <View style={s.cabecalho}>
        <Ionicons name="time-outline" size={16} color={cores.textoSecundario} />
        <Text style={s.titulo}>Horário de partida</Text>
      </View>
      <View style={s.linha}>
        <Pressable
          disabled={desabilitado}
          accessibilityRole="button"
          accessibilityState={{ selected: modo === "agora" }}
          onPress={() => {
            onMudarModo("agora");
            onInvalidarRota();
          }}
          style={[s.botao, modo === "agora" && s.botaoAtivo]}
        >
          <Text style={[s.botaoTexto, modo === "agora" && s.botaoTextoAtivo]}>
            Sair agora
          </Text>
        </Pressable>
        <Pressable
          disabled={desabilitado}
          accessibilityRole="button"
          accessibilityState={{ selected: modo === "agendar" }}
          onPress={() => {
            onMudarModo("agendar");
            onInvalidarRota();
          }}
          style={[s.botao, modo === "agendar" && s.botaoAtivo]}
        >
          <Text style={[s.botaoTexto, modo === "agendar" && s.botaoTextoAtivo]}>
            Agendar
          </Text>
        </Pressable>
      </View>

      {modo === "agendar" && (
        <View style={s.painelAgendar}>
          <View style={s.linha}>
            <Pressable
              disabled={desabilitado}
              accessibilityRole="button"
              accessibilityState={{ selected: dia === "hoje" }}
              onPress={() => {
                onMudarDia("hoje");
                onInvalidarRota();
              }}
              style={[s.botao, dia === "hoje" && s.botaoAtivo]}
            >
              <Text style={[s.botaoTexto, dia === "hoje" && s.botaoTextoAtivo]}>
                Hoje
              </Text>
            </Pressable>
            <Pressable
              disabled={desabilitado}
              accessibilityRole="button"
              accessibilityState={{ selected: dia === "amanha" }}
              onPress={() => {
                onMudarDia("amanha");
                onInvalidarRota();
              }}
              style={[s.botao, dia === "amanha" && s.botaoAtivo]}
            >
              <Text
                style={[s.botaoTexto, dia === "amanha" && s.botaoTextoAtivo]}
              >
                Amanhã
              </Text>
            </Pressable>
            <TextInput
              value={hora}
              onChangeText={(texto) => {
                onMudarHora(texto);
                onInvalidarRota();
              }}
              placeholder="HH:MM"
              placeholderTextColor={cores.textoSecundario}
              accessibilityLabel="Horário de partida (HH:MM)"
              maxLength={5}
              keyboardType="numbers-and-punctuation"
              editable={!desabilitado}
              style={s.input}
            />
          </View>
          {validacao && !validacao.ok && (
            <Text style={s.erro} accessibilityRole="alert">
              {validacao.erro}
            </Text>
          )}
        </View>
      )}
    </View>
  );
}

const s = StyleSheet.create({
  container: { marginTop: 15, gap: 8 },
  cabecalho: { flexDirection: "row", alignItems: "center", gap: 6 },
  titulo: { fontSize: 12, fontWeight: "600", color: cores.textoPrincipal },
  linha: { flexDirection: "row", flexWrap: "wrap", gap: 6, alignItems: "center" },
  botao: {
    borderRadius: 10,
    borderWidth: 1,
    borderColor: cores.borda,
    backgroundColor: cores.fundoCampo,
    paddingVertical: 7,
    paddingHorizontal: 11,
  },
  botaoAtivo: {
    borderColor: cores.acao,
    backgroundColor: cores.fundoSelecionado,
  },
  botaoTexto: { fontSize: 12, fontWeight: "600", color: cores.textoPrincipal },
  botaoTextoAtivo: { color: cores.acao },
  painelAgendar: { gap: 6 },
  input: {
    minWidth: 86,
    borderRadius: 10,
    borderWidth: 1,
    borderColor: cores.borda,
    backgroundColor: cores.fundoCampo,
    paddingVertical: 7,
    paddingHorizontal: 10,
    fontSize: 13,
    fontFamily: fonteInterface,
    color: cores.textoPrincipal,
  },
  erro: { fontSize: 11, color: cores.aviso },
});
