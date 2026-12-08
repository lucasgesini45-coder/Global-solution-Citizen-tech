import React, { useEffect, useRef, useState } from "react";
import { Platform, Pressable, StyleSheet } from "react-native";

// RN Web trata Espaço como ativação de botão, mas não de checkbox.
// Complementa somente os papéis que precisam de Espaço, sem mudar
// Enter, clique, toque ou a implementação nativa de Pressable.
export default function ControlePressionavel({
  style, onFocus, onBlur, accessibilityRole = "button", disabled, onPress, ...props
}: React.ComponentProps<typeof Pressable>) {
  const [focado, setFocado] = useState(false);
  const controle = useRef<React.ComponentRef<typeof Pressable>>(null);
  const acionavel = !!onPress;

  useEffect(() => {
    if (Platform.OS !== "web" || disabled || !acionavel ||
        !["checkbox", "radio", "switch", "tab"].includes(accessibilityRole)) return;

    const elemento = controle.current as unknown as HTMLElement | null;
    if (!elemento || typeof elemento.addEventListener !== "function") return;
    let armado = false;
    const espaco = (e: KeyboardEvent) => e.key === " " || e.key === "Spacebar";

    const pressionar = (e: KeyboardEvent) => {
      if (e.target !== elemento || !espaco(e) || e.altKey || e.ctrlKey || e.metaKey) return;
      e.preventDefault();
      e.stopPropagation();
      if (!e.repeat) armado = true;
    };
    const soltar = (e: KeyboardEvent) => {
      if (e.target !== elemento || !espaco(e)) return;
      e.preventDefault();
      e.stopPropagation();
      const ativar = armado && elemento.ownerDocument.activeElement === elemento;
      armado = false;
      // Uma única ativação no keyup, pelo caminho normal de clique/onPress.
      if (ativar) elemento.click();
    };
    const cancelar = () => { armado = false; };
    elemento.addEventListener("keydown", pressionar, true);
    elemento.addEventListener("keyup", soltar, true);
    elemento.addEventListener("blur", cancelar);
    return () => {
      elemento.removeEventListener("keydown", pressionar, true);
      elemento.removeEventListener("keyup", soltar, true);
      elemento.removeEventListener("blur", cancelar);
    };
  }, [accessibilityRole, disabled, acionavel]);

  return (
    <Pressable
      {...props}
      ref={controle}
      disabled={disabled}
      onPress={onPress}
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
