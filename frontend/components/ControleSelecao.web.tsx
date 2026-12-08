import React, { useState } from "react";
import { StyleSheet } from "react-native";
import type { ControleSelecaoProps } from "./ControleSelecao";

// Um button HTML com papel ARIA conserva ativação nativa por Espaço,
// Enter, mouse e toque. Não sintetiza eventos nem depende do Pressable web.
export default function ControleSelecao({
  accessibilityRole, accessibilityLabel, accessibilityState, disabled,
  onPress, style, children,
}: ControleSelecaoProps) {
  const [focado, setFocado] = useState(false);
  const bloqueado = !!(disabled || accessibilityState?.disabled);
  const {
    paddingHorizontal, paddingVertical, ...rest
  } = StyleSheet.flatten(style) || {};
  const visual: React.CSSProperties = {
    display: "flex", flexDirection: "column", alignItems: "flex-start",
    boxSizing: "border-box", background: "transparent", border: 0,
    padding: 0, margin: 0, font: "inherit", textAlign: "left",
    cursor: bloqueado ? "default" : "pointer",
    ...(rest as unknown as React.CSSProperties),
    ...(paddingHorizontal == null ? {} : {
      paddingLeft: paddingHorizontal, paddingRight: paddingHorizontal,
    }),
    ...(paddingVertical == null ? {} : {
      paddingTop: paddingVertical, paddingBottom: paddingVertical,
    }),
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
