import React, { useState } from "react";
import { Platform, Pressable, StyleSheet } from "react-native";

// Mantém as propriedades nativas e destaca o foco dos controles no navegador.
export default function ControlePressionavel({
  style, onFocus, onBlur, accessibilityRole = "button", ...props
}: React.ComponentProps<typeof Pressable>) {
  const [focado, setFocado] = useState(false);
  return (
    <Pressable
      {...props}
      accessibilityRole={accessibilityRole}
      onFocus={event => { setFocado(true); onFocus?.(event); }}
      onBlur={event => { setFocado(false); onBlur?.(event); }}
      style={state => [
        typeof style === "function" ? style(state) : style,
        Platform.OS === "web" && focado && estilos.foco,
      ]}
    />
  );
}

const estilos = StyleSheet.create({
  foco: { outlineStyle: "solid", outlineWidth: 3, outlineColor: "#172f50", outlineOffset: 3 },
});
