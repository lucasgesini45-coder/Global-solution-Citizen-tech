import React from "react";
import { Pressable, type AccessibilityState, type StyleProp, type ViewStyle } from "react-native";

export interface ControleSelecaoProps {
  accessibilityRole: "checkbox" | "tab";
  accessibilityLabel?: string;
  accessibilityState?: AccessibilityState;
  disabled?: boolean;
  onPress: () => void;
  style?: StyleProp<ViewStyle>;
  children: React.ReactNode;
}

// Android/iOS preservam o controle nativo e suas propriedades de acessibilidade.
export default function ControleSelecao(props: ControleSelecaoProps) {
  return <Pressable {...props} />;
}
