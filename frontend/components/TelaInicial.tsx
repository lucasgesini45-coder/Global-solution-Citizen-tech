import { Ionicons } from "@expo/vector-icons";
import React, { useRef } from "react";
import { Image, Pressable, ScrollView, StyleSheet, Text, View, useWindowDimensions } from "react-native";
import heroImage from "./heroImage";

const recursos = [
  {
    icone: "map-outline",
    titulo: "Trajetos no mapa",
    descricao: "Veja onde embarcar, desembarcar e fazer baldeações ao combinar caminhada, ônibus, metrô e trem.",
  },
  {
    icone: "time-outline",
    titulo: "Horários e tarifas",
    descricao: "Confira as partidas de ônibus e as referências de tarifa quando houver dados para o trajeto.",
  },
  {
    icone: "walk-outline",
    titulo: "Preferências de caminhada",
    descricao: "Priorize percursos com menos caminhada e veja quando faltam informações sobre acessibilidade.",
  },
  {
    icone: "chatbubbles-outline",
    titulo: "Assistente cidadão",
    descricao: "Tire dúvidas sobre cartões de transporte, gratuidades e serviços de mobilidade.",
  },
] as const;

const cores = {
  fundo: "#f7f7ef",
  papel: "#fffef8",
  tinta: "#122c33",
  texto: "#435c5f",
  linha: "#ccd7ce",
  verde: "#d9f27a",
  azul: "#15477b",
};

export default function TelaInicial({ abrir }: { abrir: () => void }) {
  const { width } = useWindowDimensions();
  const compacto = width < 800;
  const scroll = useRef<ScrollView>(null);
  const posicaoRecursos = useRef(0);

  return (
    <ScrollView ref={scroll} style={s.pagina}>
      <View style={[s.limite, compacto && s.limiteCompacto]}>
        <View style={s.cabecalho}>
          <View style={s.marca}>
            <View style={s.iconeMarca} aria-hidden>
              <Ionicons name="navigate" size={20} color={cores.verde} />
            </View>
            <Text style={s.nome}>Rota Viva</Text>
          </View>
          <Pressable
            accessibilityRole="button"
            onPress={() => scroll.current?.scrollTo({ y: posicaoRecursos.current })}
            style={({ pressed }) => [s.link, pressed && s.linkAtivo]}
          >
            <Text style={s.linkTexto}>Funcionalidades</Text>
          </Pressable>
        </View>

        <View style={[s.hero, compacto && s.heroCompacto]}>
          <View style={s.heroTexto}>
            <View style={s.cidade}>
              <Ionicons name="location-outline" size={17} color={cores.azul} />
              <Text style={s.cidadeTexto}>São Paulo e região</Text>
            </View>
            <Text accessibilityRole="header" aria-level={1} style={[s.titulo, compacto && s.tituloCompacto]}>
              Planeje sua viagem de transporte público
            </Text>
            <Text style={s.descricao}>
              Escolha de onde você sai e para onde vai. Veja as etapas da viagem, as baldeações e quanto você vai caminhar.
            </Text>
            <Pressable
              accessibilityRole="button"
              onPress={abrir}
              style={({ pressed }) => [s.botao, pressed && s.botaoAtivo]}
            >
              <Text style={s.botaoTexto}>Planejar viagem</Text>
              <Ionicons name="arrow-forward" size={20} color={cores.tinta} />
            </Pressable>
          </View>

          <View style={[s.visual, compacto && s.visualCompacto]}>
            <Image source={heroImage} style={s.imagem} resizeMode="cover" accessible={false} />
            <View style={s.modos}>
              <View style={s.modo}>
                <Ionicons name="bus-outline" size={17} color={cores.azul} />
                <Text style={s.modoTexto}>Ônibus</Text>
              </View>
              <View style={s.modo}>
                <Ionicons name="train-outline" size={17} color={cores.azul} />
                <Text style={s.modoTexto}>Metrô e trem</Text>
              </View>
              <View style={s.modo}>
                <Ionicons name="walk-outline" size={17} color={cores.azul} />
                <Text style={s.modoTexto}>Caminhada</Text>
              </View>
            </View>
          </View>
        </View>

        <View onLayout={(event) => { posicaoRecursos.current = event.nativeEvent.layout.y; }} style={s.recursos}>
          <Text accessibilityRole="header" aria-level={2} style={[s.subtitulo, compacto && s.subtituloCompacto]}>
            O que você pode consultar
          </Text>
          <View style={s.lista}>
            {recursos.map(({ icone, titulo, descricao }) => (
              <View key={titulo} style={[s.recurso, compacto && s.recursoCompacto]}>
                <View style={s.iconeRecurso} aria-hidden>
                  <Ionicons name={icone} size={22} color={cores.azul} />
                </View>
                <View style={s.recursoConteudo}>
                  <Text accessibilityRole="header" aria-level={3} style={s.recursoTitulo}>{titulo}</Text>
                  <Text style={s.recursoDescricao}>{descricao}</Text>
                </View>
              </View>
            ))}
          </View>
        </View>

        <View style={s.rodape}>
          <Text style={s.rodapeMarca}>Rota Viva</Text>
          <Text style={s.rodapeTexto}>Planejador de mobilidade urbana</Text>
        </View>
      </View>
    </ScrollView>
  );
}

const s = StyleSheet.create({
  pagina: { flex: 1, backgroundColor: cores.fundo },
  limite: { width: "100%", maxWidth: 1360, alignSelf: "center", paddingHorizontal: 48 },
  limiteCompacto: { paddingHorizontal: 20 },
  cabecalho: {
    minHeight: 82, flexDirection: "row", flexWrap: "wrap", justifyContent: "space-between",
    alignItems: "center", alignContent: "center", gap: 8, borderBottomWidth: 1, borderBottomColor: cores.linha,
  },
  marca: { flexDirection: "row", alignItems: "center", gap: 10 },
  iconeMarca: {
    width: 38, height: 38, borderRadius: 11, alignItems: "center", justifyContent: "center",
    backgroundColor: cores.tinta,
  },
  nome: { color: cores.tinta, fontSize: 24, fontWeight: "800", letterSpacing: -0.7 },
  link: { minHeight: 44, justifyContent: "center", paddingHorizontal: 8, borderRadius: 6 },
  linkAtivo: { backgroundColor: "#e7eee1" },
  linkTexto: { color: cores.tinta, fontWeight: "600", fontSize: 14 },
  hero: { flexDirection: "row", alignItems: "stretch", paddingVertical: 42, gap: 38 },
  heroCompacto: { flexDirection: "column", paddingVertical: 32, gap: 28 },
  heroTexto: { flex: 1, justifyContent: "center", alignItems: "flex-start", gap: 22, paddingVertical: 12 },
  cidade: { flexDirection: "row", alignItems: "center", gap: 6 },
  cidadeTexto: { color: cores.azul, fontSize: 15, fontWeight: "700" },
  titulo: { color: cores.tinta, fontSize: 60, fontWeight: "800", letterSpacing: -2.9, lineHeight: 62 },
  tituloCompacto: { fontSize: 40, lineHeight: 44, letterSpacing: -1.5, maxWidth: 560 },
  descricao: { maxWidth: 440, color: cores.texto, fontSize: 17, lineHeight: 26 },
  botao: {
    minHeight: 54, flexDirection: "row", alignItems: "center", justifyContent: "center", flexWrap: "wrap",
    gap: 18, paddingHorizontal: 20, paddingVertical: 10, backgroundColor: cores.verde, borderRadius: 10,
  },
  botaoAtivo: { backgroundColor: "#c6e862" },
  botaoTexto: { fontSize: 16, fontWeight: "800", color: cores.tinta },
  visual: {
    flex: 1.12, minHeight: 435, justifyContent: "flex-end", overflow: "hidden", backgroundColor: cores.azul,
    borderRadius: 20,
  },
  visualCompacto: { flex: 0, minHeight: 250 },
  imagem: { ...StyleSheet.absoluteFillObject, width: "100%", height: "100%" },
  modos: {
    flexDirection: "row", flexWrap: "wrap", gap: 12, margin: 12,
    alignSelf: "flex-start", backgroundColor: cores.papel, padding: 12, borderRadius: 10,
  },
  modo: { flexDirection: "row", alignItems: "center", gap: 5 },
  modoTexto: { color: cores.tinta, fontWeight: "700", fontSize: 12 },
  recursos: { paddingTop: 32, paddingBottom: 42, borderTopWidth: 1, borderTopColor: cores.linha, gap: 20 },
  subtitulo: { color: cores.tinta, fontSize: 38, lineHeight: 46, letterSpacing: -1, fontWeight: "800" },
  subtituloCompacto: { fontSize: 29, lineHeight: 35 },
  lista: { flexDirection: "row", flexWrap: "wrap", justifyContent: "space-between" },
  recurso: {
    width: "48%", flexDirection: "row", alignItems: "flex-start", gap: 14,
    borderBottomWidth: 1, borderBottomColor: cores.linha, paddingVertical: 19,
  },
  recursoCompacto: { width: "100%" },
  iconeRecurso: {
    width: 42, height: 42, alignItems: "center", justifyContent: "center",
    borderRadius: 12, backgroundColor: "#e5ede2",
  },
  recursoConteudo: { flex: 1, gap: 5 },
  recursoTitulo: { color: cores.tinta, fontSize: 17, fontWeight: "800" },
  recursoDescricao: { color: cores.texto, fontSize: 15, lineHeight: 23, maxWidth: 390 },
  rodape: {
    minHeight: 72, flexDirection: "row", flexWrap: "wrap", alignItems: "center", alignContent: "center", gap: 12,
    justifyContent: "space-between", borderTopWidth: 1, borderTopColor: cores.linha, paddingVertical: 12,
  },
  rodapeMarca: { color: cores.tinta, fontSize: 16, fontWeight: "800" },
  rodapeTexto: { color: cores.texto, fontSize: 13 },
});
