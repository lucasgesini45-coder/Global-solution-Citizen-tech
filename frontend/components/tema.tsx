import React from "react";
import { Platform, Text as RNText, type TextProps } from "react-native";

export const cores = {
  acao: "#0069d2",
  textoPrincipal: "#1d2633",
  textoSecundario: "#526a82",
  fundoCampo: "#f0f5fa",
  fundoSelecionado: "#eef6ff",
  borda: "#dbe4ee",
  aviso: "#825c24",
  cartaoFundo: "#fff",
  cartaoRaio: 12,
} as const;

// Aparência iOS: usa a fonte de sistema (SF Pro em Apple) sem baixar fontes.
// No Windows, usa Segoe UI; no Android/iOS, mantém a fonte nativa.
export const fonteInterface =
  Platform.OS === "web"
    ? "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', Arial, sans-serif"
    : undefined;

export function Text(props: TextProps) {
  return (
    <RNText
      {...props}
      style={[fonteInterface ? { fontFamily: fonteInterface } : null, props.style]}
    />
  );
}

export function horarioBR(valor?: string | null): string {
  if (!valor || !/(Z|[+-]\d\d:\d\d)$/.test(valor)) return "não informado";
  const data = new Date(valor);
  if (!Number.isFinite(data.getTime())) return "não informado";
  return data.toLocaleString("pt-BR", {
    timeZone: "America/Sao_Paulo",
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function moedaBR(centavos: number): string {
  return "R$ " + (centavos / 100).toFixed(2).replace(".", ",");
}
