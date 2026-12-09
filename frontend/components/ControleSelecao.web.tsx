import React, { useState } from "react";
import { StyleSheet } from "react-native";
import type { ControleSelecaoProps } from "./ControleSelecao";

// Valores animados e símbolos do React Native não são valores CSS de DOM.
// O componente recebe apenas os estilos estáticos usados pelo planejador.
function dimensaoCss(valor: unknown): string | number | undefined {
  if (typeof valor === "number" && Number.isFinite(valor)) return valor;
  if (typeof valor === "string") return valor;
  return undefined;
}

// Um button HTML com papel ARIA conserva ativação nativa por Espaço,
// Enter, mouse e toque. Não sintetiza eventos nem depende do Pressable web.
export default function ControleSelecao({
  accessibilityRole, accessibilityLabel, accessibilityState, disabled,
  onPress, style, children,
}: ControleSelecaoProps) {
  const [focado, setFocado] = useState(false);
  const bloqueado = !!(disabled || accessibilityState?.disabled);
  const origem = StyleSheet.flatten(style) || {};
  const horizontal = dimensaoCss(origem.paddingHorizontal);
  const vertical = dimensaoCss(origem.paddingVertical);
  const visual: React.CSSProperties = {
    display: "flex",
    flexDirection: origem.flexDirection ?? "column",
    alignItems: origem.alignItems ?? "flex-start",
    justifyContent: origem.justifyContent,
    flexWrap: origem.flexWrap,
    gap: dimensaoCss(origem.gap),
    rowGap: dimensaoCss(origem.rowGap),
    columnGap: dimensaoCss(origem.columnGap),
    width: dimensaoCss(origem.width),
    minWidth: dimensaoCss(origem.minWidth),
    minHeight: dimensaoCss(origem.minHeight),
    boxSizing: "border-box",
    backgroundColor: typeof origem.backgroundColor === "string" ? origem.backgroundColor : "transparent",
    border: 0,
    borderRadius: dimensaoCss(origem.borderRadius),
    margin: 0,
    padding: dimensaoCss(origem.padding) ?? 0,
    paddingLeft: dimensaoCss(origem.paddingLeft) ?? horizontal,
    paddingRight: dimensaoCss(origem.paddingRight) ?? horizontal,
    paddingTop: dimensaoCss(origem.paddingTop) ?? vertical,
    paddingBottom: dimensaoCss(origem.paddingBottom) ?? vertical,
    font: "inherit",
    textAlign: "left",
    cursor: bloqueado ? "default" : "pointer",
    ...(focado ? { outline: "3px solid #172f50", outlineOffset: 3 } : {}),
  };
  return (
    <button
      type="button"
      role={accessibilityRole}
      aria-label={accessibilityLabel}
      aria-checked={accessibilityRole === "checkbox" ? accessibilityState?.checked ?? false : undefined}
      aria-selected={accessibilityRole === "tab" ? accessibilityState?.selected ?? false : undefined}
      disabled={bloqueado}
      onClick={onPress}
      onFocus={() => setFocado(true)}
      onBlur={() => setFocado(false)}
      style={visual}
    >
      {children}
    </button>
  );
}
