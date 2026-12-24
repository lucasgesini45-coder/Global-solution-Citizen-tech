import React, { useEffect, useRef, useState } from "react";
import { ActivityIndicator, ScrollView, StyleSheet,
 Text as RNText, TextInput, View, Platform, useWindowDimensions } from "react-native";
import { Ionicons } from "@expo/vector-icons";
import * as Location from "expo-location";
import MapaPreview from "../components/MapaPreview";
import Pressable from "../components/ControlePressionavel";
import { textoTrocas } from "../utils/trocasTrajeto";
import { compararRotas } from "../utils/compararRotas";
import { comNumero, textoNormalizado } from "../utils/enderecoNumero";
import { nomeModal, nomeLocal, textoCaminhada } from "../utils/textosTrajeto";
import { prepararExportacao, baixarTrajeto, ContextoSelecao } from "../utils/exportarTrajeto";

const API = (process.env.EXPO_PUBLIC_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

// Aparência iOS: usa a fonte de sistema (SF Pro em Apple) sem baixar fontes.
// No Windows, usa Segoe UI; no Android/iOS, mantém a fonte nativa.
const fonteInterface = Platform.OS === "web"
  ? "-apple-system, BlinkMacSystemFont, 'SF Pro Text', 'Segoe UI', Arial, sans-serif"
  : undefined;
function Text(props: React.ComponentProps<typeof RNText>) {
  return <RNText {...props} style={[fonteInterface?{fontFamily:fonteInterface}:null,props.style]} />;
}

type Icon = React.ComponentProps<typeof Ionicons>["name"];
type Modal = "todos"|"ferroviario"|"onibus"|"ape";
type Acesso = {id:string;nome:string;endereco:string;detalhe:string;fonte:string;aviso:string};
type Endereco = {aviso_localizacao?:string;numero?:string|null;nome_fonte?:string;acessos_documentados?:Acesso[];numero_compartilhado?:boolean;ref_entradas?:string;entrada_mapa?:boolean;logradouro?:string;cidade?:string;acesso_documentado?:Acesso;nome:string;lat:number;lon:number;fonte:string;numero_solicitado?:string|null;numero_confirmado?:boolean;aviso_numero?:string|null};
type Trecho = {metadados_provedor?:{tripId?:string};geometria_sem_deslocamento?:boolean;aviso_geometria?:string|null;modal:string;linha?:string|null;cor_linha?:string|null;paradas?:{nome:string;lat:number;lon:number}[];destino_linha?:string|null;de:string;para:string;tempo_min:number;trajeto:number[][]};
type Resultado = {estimativa_tarifa?:{rotulo_fonte?:string;status:string;cenarios:{pagamento:string;centavos:number}[];aviso:string;fonte:string;consultada_em:string};priorizou_menos_caminhada?:boolean;alternativas?:Resultado[];aviso_alternativas?:string;tipo:string;fonte:string;tempo_min:number;distancia_m:number|null;tarifa_centavos:number|null;seguranca:{status:string};trajeto:number[][];trechos?:Trecho[];aviso:string;modal?:string;caminhada_m?:number|null;caminhada_longa?:boolean;acessibilidade?:{status:string;aviso:string;solicitou_sem_degraus?:boolean}};
type Consulta = {resposta:string;origem_resposta:string;fontes:{referencia:string;data_verificacao:string}[];sugestoes:string[];aviso:string|null;rota:Resultado|null};
type RotaDemo = {ordem:number;tempo_total_min:number;espera_min:number;caminhada_m:number;baldeacoes:number;saida:string;chegada:string;custo:{centavos:number|null;confirmado:boolean};seguranca:{status:string};acessibilidade:string;trechos:{tipo:string;modal:string|null;linha:string|null}[]};
type RespostaDemo = {modo:string;origem_dados:string;cenario:string;partida_exemplo:string;aviso:string;resultado:{rotas:RotaDemo[];erro?:{mensagem:string}|null}};


const transportes: {id:Modal;nome:string;icone:Icon}[] = [
 {id:"ferroviario",nome:"Metrô",icone:"train-outline"},
 {id:"onibus",nome:"Ônibus",icone:"bus-outline"},
 {id:"ape",nome:"A pé",icone:"walk-outline"},
];
const sugestoesChat=["Como emitir cartão?","Quem tem direito à gratuidade?","Quais são meus direitos?","Como funciona a integração?"];

function Icone({name,color="#5e62bd",size=20}:{name:Icon;color?:string;size?:number}) {
 return <Ionicons name={name} color={color} size={size} accessible={false} aria-hidden={true}/>;
}

function EntradasMapa({local,selecionar,buscarAcesso}:{local:Endereco;selecionar:(p:Endereco)=>void;buscarAcesso:(a:Acesso)=>void}){
 const [tentativa,repetir]=useState(0);
 const [falhou,marcarFalha]=useState(false);
 const [aberto,abrir]=useState(false);
 const [opcoes,atualizar]=useState<Endereco[]>([]);
 const [aviso,informar]=useState("");
 useEffect(()=>{
   if(!aberto||!local.ref_entradas)return;
   const controle=new AbortController();
   marcarFalha(false);
   informar("Consultando portões no mapa…");
   atualizar([]);
   (async()=>{
     try{
       const r=await fetch(API+"/enderecos/entradas?ref="+encodeURIComponent(local.ref_entradas!),{signal:controle.signal});
       if(!r.ok){
         if(controle.signal.aborted)return;
         marcarFalha(true);
         informar(r.status===429?"Muitas consultas seguidas. Aguarde alguns segundos e tente novamente.":
           r.status===404?"Atualize e reinicie a API para consultar entradas.":
           "Não foi possível consultar as entradas. O serviço do mapa está indisponível. Você pode usar o endereço geral.");
         return;
       }
       const dados=await r.json();
       if(controle.signal.aborted)return;
       const itens:Endereco[]=dados.entradas.filter((e:Endereco)=>e.nome&&Number.isFinite(e.lat)&&Number.isFinite(e.lon));
       atualizar(itens);
       informar(itens.length?"Confira o portão antes de escolher. A abertura e o acesso sem escadas não foram verificados. © OpenStreetMap contributors":"Nenhuma entrada identificada no mapa. Você pode usar o endereço geral ou marcar o ponto no mapa.");
     }catch{
       if(!controle.signal.aborted){marcarFalha(true);informar("Não foi possível consultar as entradas. Confira a conexão com o aplicativo.");}
     }
   })();
   return ()=>controle.abort();
 },[aberto,local,tentativa]);
 return <View style={{paddingHorizontal:12}}>
   <Pressable accessibilityRole="button" accessibilityState={{expanded:aberto}}
     accessibilityLabel={(aberto?"Fechar entradas de ":"Ver entradas de ")+local.nome}
     onPress={()=>abrir(!aberto)} style={{minHeight:48,justifyContent:"center"}}>
     <Text style={{color:"#145a94"}}>{aberto?"Fechar entradas":"Ver entradas no mapa do local"}</Text>
   </Pressable>
   {aberto&&<View>
     {!!local.acessos_documentados?.length&&<View>
       <Text style={s.dropText}>Acessos informados pela instituição</Text>
       {local.acessos_documentados.map(a=><Pressable key={a.id} accessibilityRole="button"
         accessibilityLabel={"Consultar endereço de "+a.nome} onPress={()=>buscarAcesso(a)}
         style={{paddingVertical:12,minHeight:48}}>
         <Text style={{color:"#145a94"}}>{a.nome}</Text>
         <Text style={s.hint}>{a.endereco}. {a.detalhe}</Text>
         <Text style={s.hint}>Buscar endereço aproximado deste acesso</Text>
       </Pressable>)}
     </View>}
     <Text accessibilityLiveRegion="polite" style={s.hint}>{aviso}</Text>
     {falhou&&<Pressable accessibilityRole="button" onPress={()=>repetir(n=>n+1)} style={{minHeight:48,justifyContent:"center"}}>
       <Text style={{color:"#145a94"}}>Tentar consultar portões novamente</Text>
     </Pressable>}
     {opcoes.map((e,i)=><Pressable key={i} accessibilityRole="button" accessibilityLabel={"Escolher "+e.nome+" de "+local.nome}
       style={{minHeight:48,paddingVertical:10}} onPress={()=>selecionar({...e,nome:local.nome+" — "+e.nome,entrada_mapa:true})}>
       <Text style={s.dropText}>{e.nome}</Text>
     </Pressable>)}
   </View>}
 </View>;
}

function CampoEndereco({titulo,valor,mudar,selecionar,escolhido,placeholder}:{
 titulo:string;valor:string;mudar:(v:string)=>void;selecionar:(v:Endereco)=>void;
 escolhido:Endereco|null;placeholder:string;
}) {
 const [lista,setLista]=useState<Endereco[]>([]);
 const [limiteLista,setLimiteLista]=useState(8);
 const [acessos,setAcessos]=useState<Acesso[]>([]);
 const [acessoEscolhido,setAcessoEscolhido]=useState<Acesso|null>(null);
 const [numero,setNumero]=useState("");
 const [revalidar,setRevalidar]=useState<Endereco|null>(null);
 useEffect(()=>{if(escolhido)setNumero(escolhido.numero_solicitado||escolhido.numero||"");},[escolhido]);
 const [buscando,setBuscando]=useState(false);
 const [mensagem,setMensagem]=useState("");
 useEffect(()=>{
   setAcessos([]);setLista([]);setLimiteLista(8);
   if(escolhido || valor.trim().length<4){setLista([]);setMensagem("");setBuscando(false);return;}
   const controller=new AbortController();
   const timer=setTimeout(async()=>{
     setBuscando(true);setMensagem("");
     try{
       const resp=await fetch(API+"/enderecos/sugestoes?q="+encodeURIComponent(valor.trim())+"&numero="+encodeURIComponent(numero),{signal:controller.signal});
       if(!resp.ok){
         const detalhe=await resp.json().catch(()=>null);
         setLista([]);
         setMensagem(resp.status===429?"Muitas pesquisas seguidas. Tente novamente em alguns segundos.":(detalhe?.detail||"Não foi possível consultar os endereços. Confira o backend."));
         return;
       }
       const data=await resp.json();
       if(controller.signal.aborted)return;
       setAcessos(Array.isArray(data.acessos)?data.acessos:[]);
       const pontos:Endereco[]=Array.isArray(data.resultados)?data.resultados.filter((p:Endereco)=>Number.isFinite(p.lat)&&Number.isFinite(p.lon)).slice(0,20):[];
       const normalizar=(v:string)=>v.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim().replace(/^av\.?\s+/,"avenida ").replace(/^r\.?\s+/,"rua ");
       const opcoes=acessoEscolhido?pontos.filter(p=>(p.numero_confirmado===true||p.numero_compartilhado===true)&&
         normalizar(p.logradouro||"")===normalizar(acessoEscolhido.endereco.split(",")[0])&&
         normalizar(p.cidade||"")===normalizar(acessoEscolhido.endereco.split(",").slice(-1)[0])):pontos;
       if(revalidar&&numero.trim()){
         const mesmaRua=opcoes.filter(p=>
           textoNormalizado(p.logradouro||"")===textoNormalizado(revalidar.logradouro||"")&&
           !!p.logradouro&&!!p.cidade&&textoNormalizado(p.cidade)===textoNormalizado(revalidar.cidade||"")&&
           (p.numero_confirmado===true||(p.numero_compartilhado===true&&p.lat===revalidar.lat&&p.lon===revalidar.lon)));
         if(mesmaRua.length===1){
           const p=mesmaRua[0];
           selecionar({...p,nome_fonte:p.nome,nome:comNumero(p.nome,numero)});
           setRevalidar(null);setLista([]);setMensagem("");
           return;
         }
         setMensagem("Escolha abaixo o endereço com o número informado para confirmar o novo ponto.");
       }
       setLista(opcoes);
       if(data.aviso)setMensagem(data.aviso);
       if(!opcoes.length&&acessoEscolhido)setMensagem("O mapa não confirmou a rua, o número e a cidade deste acesso. Confira o endereço ou marque o ponto no mapa.");
       else if(!opcoes.length&&!data.acessos?.length)setMensagem("Nenhum endereço encontrado. Experimente informar rua e bairro ou cidade.");
     }catch(e){if(!controller.signal.aborted){setLista([]);setMensagem("Não foi possível acessar a busca em "+API+". Verifique se a API está iniciada.");}}
     finally{if(!controller.signal.aborted)setBuscando(false);}
   },850);
   return ()=>{clearTimeout(timer);controller.abort();};
 },[valor,escolhido,numero,acessoEscolhido,revalidar]);
 return <View style={s.autocomplete}>
   <Text style={s.inputLabel}>{titulo} {escolhido && <Icone name="checkmark-circle" color="#3d9a81" size={14}/>}</Text>
   <View style={s.inputWrap}>
     <Icone name="location-outline" size={20} color="#0069d2"/>
     <TextInput accessibilityLabel={titulo} value={valor} onChangeText={texto=>{setRevalidar(null);setNumero("");setAcessoEscolhido(null);mudar(texto);}}
       placeholder={placeholder} placeholderTextColor="#99a4c0" style={s.textInput}/>
     {buscando && <ActivityIndicator size="small" color="#635fbe"/>}
   </View>
   <View style={[s.inputWrap,{marginTop:6}]}>
     <TextInput accessibilityLabel={"Número do imóvel de "+titulo} value={numero}
       onChangeText={texto=>{
         setAcessoEscolhido(null);
         setRevalidar(escolhido||revalidar);
         setNumero(texto);
         mudar(comNumero(valor,texto));
         setLista([]);
         setMensagem("Conferindo o número informado. Aguarde as sugestões.");
       }}
       placeholder="Número do imóvel (opcional)" placeholderTextColor="#667c92" style={s.textInput}/>
   </View>
   {escolhido&&<Text style={s.hint} accessibilityLabel={"Endereço completo de "+titulo}>{escolhido.nome}</Text>}
   {escolhido?.aviso_localizacao&&<Text accessibilityRole="alert" style={s.hint}>{escolhido.aviso_localizacao}</Text>}
   {escolhido?.entrada_mapa&&<Text style={s.hint}>Entrada escolhida no OpenStreetMap. Abertura e passagem sem escadas não verificadas.</Text>}
   {escolhido?.aviso_numero && <Text accessibilityRole="alert" style={s.hint}>{"Número solicitado: "+escolhido.numero_solicitado+". "+escolhido.aviso_numero}</Text>}
   {(escolhido?.acesso_documentado||(!escolhido&&acessoEscolhido))&&<Text style={s.hint}>{(escolhido?.acesso_documentado||acessoEscolhido)?.nome}. {(escolhido?.acesso_documentado||acessoEscolhido)?.aviso}</Text>}
   {!escolhido&&!acessoEscolhido&&!!acessos.length&&<View style={s.drop}>
     <Text style={s.hint}>Escolha o setor ou acesso que você procura:</Text>
     {acessos.map(acesso=><View key={acesso.id} style={{padding:10,gap:5}}>
       <Text style={s.dropText}>{acesso.nome}</Text>
       <Text style={s.hint}>{acesso.endereco}. {acesso.detalhe}</Text>
       <Text style={s.hint}>{acesso.aviso}</Text>
       <Pressable accessibilityRole="button" accessibilityLabel={"Buscar endereço do acesso "+acesso.nome} onPress={()=>{
         setRevalidar(null);setAcessoEscolhido(acesso);setNumero("");setLista([]);setAcessos([]);mudar(acesso.endereco);
       }} style={{padding:10,borderWidth:1,borderColor:"#1767ad",borderRadius:8}}>
         <Text style={{color:"#145a94"}}>Buscar endereço deste acesso</Text>
       </Pressable>
     </View>)}
   </View>}
   {!!lista.length && <View style={s.drop} accessibilityLabel={"Sugestões de "+titulo}>
     {lista.slice(0,limiteLista).map((end,i)=><View key={end.ref_entradas||i}><Pressable style={s.dropItem} onPress={()=>{setRevalidar(null);selecionar({...end,nome_fonte:end.nome,nome:end.numero_solicitado?comNumero(end.nome,end.numero_solicitado):end.nome,...(acessoEscolhido?{acesso_documentado:acessoEscolhido}:{})});setLista([]);setAcessos([]);setMensagem("");}} accessibilityRole="button" accessibilityLabel={(end.numero_compartilhado?"Usar ponto aproximado de ":"Selecionar ")+end.nome}>
       <Icone name="location-outline" color="#5b67b2" size={17}/>
       <View style={{flex:1}}><Text style={s.dropText}>{end.nome}</Text>{end.aviso_localizacao&&<Text style={s.hint}>{end.aviso_localizacao}</Text>}{end.aviso_numero&&<Text style={s.hint}>{end.aviso_numero}</Text>}</View>
     </Pressable>
     {end.ref_entradas&&!acessoEscolhido&&!end.aviso_numero&&<EntradasMapa local={end} buscarAcesso={a=>{
       setRevalidar(null);setAcessoEscolhido(a);setNumero("");setLista([]);setAcessos([]);mudar(a.endereco);
     }} selecionar={p=>{
       setRevalidar(null);selecionar(p);setLista([]);setAcessos([]);setMensagem("");
     }}/>}
     </View>)}
     {lista.length>limiteLista&&<Pressable accessibilityRole="button" accessibilityLabel={"Mostrar mais endereços de "+titulo} onPress={()=>setLimiteLista(n=>n+8)} style={{minHeight:48,padding:12}}>
       <Text style={{color:"#145a94"}}>Mostrar mais endereços</Text>
     </Pressable>}
   </View>}
   {!!mensagem && !escolhido && <Text style={s.hint}>{mensagem}</Text>}
 </View>;
}

export default function Home(){
 const {width}=useWindowDimensions();const mobile=width<1180;
 const [modal,setModal]=useState<Modal>("todos");
 const [origem,setOrigem]=useState("");const [destino,setDestino]=useState("");
 const [origemGeo,setOrigemGeo]=useState<Endereco|null>(null);const [destinoGeo,setDestinoGeo]=useState<Endereco|null>(null);
 const [localizando,setLocalizando]=useState(false);const [carregando,setCarregando]=useState(false);
 const [erro,setErro]=useState("");const [respostaRotas,guardarRotas]=useState<Resultado|null>(null);
 const [indiceRota,setIndiceRota]=useState(0);
 const alternativas=respostaRotas?.alternativas?.length?respostaRotas.alternativas:[...(respostaRotas?[respostaRotas]:[])];
 const resultado=alternativas[indiceRota]||null;
 const comparacao=compararRotas(alternativas);
 const [recebidoEm,setRecebidoEm]=useState<string|null>(null);
 const [contextoResultado,setContextoResultado]=useState<ContextoSelecao|null>(null);
 const [avisoExportacao,setAvisoExportacao]=useState("");
 function setResultado(valor:Resultado|null, contexto:ContextoSelecao|null=null){setContextoResultado(valor?contexto:null);guardarRotas(valor);setIndiceRota(0);setRecebidoEm(valor?new Date().toISOString():null);setAvisoExportacao("");}
 function exportarTrajeto(){
   if(!resultado || Platform.OS!=="web")return;
   try{
     baixarTrajeto(prepararExportacao(resultado,indiceRota+1,recebidoEm,contextoResultado));
     setAvisoExportacao("Download solicitado. Confira o arquivo JSON nos downloads do navegador.");
   }catch{setAvisoExportacao("Não foi possível exportar o trajeto. Tente novamente.");}
 }
 function textoTarifa(rota:Resultado){return rota.tarifa_centavos==null?(rota.estimativa_tarifa?.status==="estimativa"?"Custo estimado por pagamento":"Custo indisponível"):rota.tarifa_centavos===0?"Sem tarifa de transporte":"R$ "+(rota.tarifa_centavos/100).toFixed(2).replace(".",",");}
 const [chatTexto,setChatTexto]=useState("");const [chat,setChat]=useState<{autor:"pessoa"|"agente";texto:string;fonte?:string;aviso?:string;sugestoes?:string[]}[]>([]);
 const [chatCarregando,setChatCarregando]=useState(false);
 const [demo,setDemo]=useState<RespostaDemo|null>(null);
 const [demoCarregando,setDemoCarregando]=useState(false);
 const [demoErro,setDemoErro]=useState("");
 const [selecionarNoMapa,setSelecionarNoMapa]=useState<"origem"|"destino"|null>(null);
 const [fotoBase,setFotoBase]=useState(false);
 const [evitarEscadas,setEvitarEscadas]=useState(false);
 const [menosCaminhada,setMenosCaminhada]=useState(false);
 const [mostrarLaboratorio,setMostrarLaboratorio]=useState(false);
 const [mostrarDetalhes,setMostrarDetalhes]=useState(false);
 const versaoPreferencias=useRef(0);
 function mudarPreferencia(tipo:"escadas"|"caminhada"){
   versaoPreferencias.current+=1;
   setResultado(null);setErro("");
   if(tipo==="escadas")setEvitarEscadas(x=>!x);
   else setMenosCaminhada(x=>!x);
 }

 // React Native Web trata Espaço apenas em elementos com papel de botão.
 // As preferências usam checkbox; preservamos Enter e o toque do Pressable.
 function tecladoPreferencia(tipo:"escadas"|"caminhada"){
   return Platform.OS==="web"?{
     onKeyDown:(event:React.KeyboardEvent<HTMLElement>)=>{
       if(event.key===" "){
         event.preventDefault();
         if(!event.repeat)mudarPreferencia(tipo);
       }
     },
   }:{};
 }

 const pontos=[origemGeo?{...origemGeo,tipo:"origem"}:null,destinoGeo?{...destinoGeo,tipo:"destino"}:null].filter((p):p is Endereco & {tipo:string}=>p!==null);
 const lat=origemGeo?.lat||destinoGeo?.lat||-23.55,lon=origemGeo?.lon||destinoGeo?.lon||-46.63;
 const bbox=[lon-.06,lat-.06,lon+.06,lat+.06].join("%2C");
 const preview="https://www.openstreetmap.org/export/embed.html?bbox="+bbox+"&layer=mapnik";

 const atualizarOrigem=(t:string)=>{versaoPreferencias.current+=1;setOrigem(t);setOrigemGeo(null);setResultado(null);setErro("");};
 const marcarNoMapa=(lat:number,lon:number)=>{
   const tipo=selecionarNoMapa;
   if(!tipo||!Number.isFinite(lat)||!Number.isFinite(lon))return;
   const ponto:Endereco={nome:"Ponto marcado no mapa ("+lat.toFixed(5)+", "+lon.toFixed(5)+")",lat,lon,fonte:"Positron / coordenadas selecionadas"};
   if(tipo==="origem"){setOrigem(ponto.nome);setOrigemGeo(ponto);}else{setDestino(ponto.nome);setDestinoGeo(ponto);}
   setSelecionarNoMapa(null);setResultado(null);setErro("");
 };
 const atualizarDestino=(t:string)=>{versaoPreferencias.current+=1;setDestino(t);setDestinoGeo(null);setResultado(null);setErro("");};
 async function obterPosicao(){
   setLocalizando(true);setErro("");
   try{
     const p=await Location.requestForegroundPermissionsAsync();
     if(p.status!=="granted"){setErro("Permissão de localização negada. Informe sua origem.");return;}
     const loc=await Location.getCurrentPositionAsync({accuracy:Location.Accuracy.Balanced});
     const e={nome:"Minha localização",lat:loc.coords.latitude,lon:loc.coords.longitude,fonte:"GPS"};
     setOrigem(e.nome);setOrigemGeo(e);setResultado(null);
   }catch{setErro("Não foi possível acessar sua localização.");}
   finally{setLocalizando(false);}
 }
 async function planejar(){
   const versao=versaoPreferencias.current;
   setErro("");setResultado(null);
   if(!origemGeo || !destinoGeo){setErro("Selecione um endereço sugerido nos dois campos para calcular a rota.");return;}
   setCarregando(true);
   try{
     const r=await fetch(API+"/rotas/reais",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({
       origem:{lat:origemGeo.lat,lon:origemGeo.lon},destino:{lat:destinoGeo.lat,lon:destinoGeo.lon},modal,
       evitar_escadas:evitarEscadas,priorizar_menos_caminhada:menosCaminhada,
     })});
     const data=await r.json().catch(()=>({}));
     if(versao!==versaoPreferencias.current)return;
     if(!r.ok)throw new Error(data.detail||"Serviço de rotas indisponível.");
     setResultado(data,{origem:origemGeo,destino:destinoGeo});
   }catch(e){if(versao===versaoPreferencias.current)setErro(e instanceof Error?e.message:"Não foi possível calcular a rota.");}
   finally{setCarregando(false);}
 }
 async function executarDemo(){
   if(demoCarregando)return;
   setDemoCarregando(true);setDemoErro("");setDemo(null);
   try{
     const resposta=await fetch(API+"/rotas/exemplo");
     const dados=await resposta.json().catch(()=>null) as (Partial<RespostaDemo> & {detail?:string}) | null;
     if(!resposta.ok)throw new Error("Erro HTTP "+resposta.status+": "+(dados?.detail||"verifique o terminal do backend."));
     if(!dados||dados.modo!=="demonstracao"||!dados.resultado||!Array.isArray(dados.resultado.rotas))
       throw new Error("O backend respondeu, mas o formato da simulação está incorreto.");
     if(dados.resultado.erro)throw new Error(dados.resultado.erro.mensagem);
     setDemo(dados as RespostaDemo);
   }catch(e){
     const mensagem=e instanceof Error?e.message:"Erro desconhecido";
     setDemoErro(/failed to fetch|network request failed|networkerror|load failed/i.test(mensagem)
       ?"Não foi possível conectar à API em "+API+". Confira se o backend Python está rodando e se /health e /rotas/exemplo abrem no navegador."
       :mensagem);
   }
   finally{setDemoCarregando(false);}
 }
 async function perguntar(pergunta=chatTexto){
   const versao=versaoPreferencias.current;
   const texto=pergunta.trim();
   if(!texto || chatCarregando)return;
   setChatTexto("");
   setChat(c=>[...c,{autor:"pessoa",texto}]);
   setChatCarregando(true);
   try{
     const r=await fetch(API+"/agente/conversar",{
       method:"POST",
       headers:{"Content-Type":"application/json"},
       body:JSON.stringify({
         pergunta:texto,
         origem:origemGeo?{lat:origemGeo.lat,lon:origemGeo.lon}:null,
         destino:destinoGeo?{lat:destinoGeo.lat,lon:destinoGeo.lon}:null,
         modal,
         priorizar_menos_caminhada:menosCaminhada,
         evitar_escadas:evitarEscadas,
       }),
     });
     const data=(await r.json().catch(()=>({}))) as Consulta & {detail?:string};
     if(versao!==versaoPreferencias.current){
       setChat(c=>[...c,{autor:"agente",texto:"As preferências mudaram durante a consulta. Faça uma nova busca com as opções atuais."}]);
       return;
     }
     if(!r.ok){
       const detail=typeof data.detail==="string"?data.detail:"Não foi possível acessar o agente.";
       throw new Error(detail);
     }
     if(data.rota && Array.isArray(data.rota.trajeto) && Array.isArray(data.rota.trechos)){
       setResultado(data.rota,{origem:origemGeo,destino:destinoGeo});
       setErro("");
     }
     const fontes=(data.fontes||[]).map(f=>f.referencia+(f.data_verificacao?" · "+f.data_verificacao:"")).join(" · ");
     const academic=data.origem_resposta==="classificador_academico"?"Base acadêmica · resposta não verificada oficialmente":undefined;
     setChat(c=>[...c,{
       autor:"agente",
       texto:data.resposta,
       fonte:fontes||academic,
       aviso:data.aviso||undefined,
       sugestoes:Array.isArray(data.sugestoes)?data.sugestoes.slice(0,3):[],
     }]);
   }catch(e){
     setChat(c=>[...c,{autor:"agente",texto:e instanceof Error?e.message:"Não foi possível consultar o agente."}]);
   }finally{setChatCarregando(false);}
 }

 return <ScrollView style={v.bg} contentContainerStyle={v.page}>
   <View style={[v.nav,mobile&&v.navMobile]}>
     <Text style={[v.navBrand,mobile&&v.navBrandMobile]}>Citizen Tech <Text style={v.navBrandAccent}>Mobilidade Urbana</Text></Text>
     {!mobile&&<View style={v.navActive}><Text style={v.navActiveText}>Planejar trajeto</Text></View>}
     <Text style={v.navMeta}>Global Solution · 2026</Text>
   </View>

   <View style={[v.container,mobile&&v.containerMobile]}>
     <View style={[v.intro,mobile&&v.introMobile]}>
       <Text style={v.eyebrow}>MENOS COMPLICAÇÃO. MAIS CIDADE.</Text>
       <Text style={[v.heading,mobile&&v.headingMobile]}>Seu próximo destino começa aqui.</Text>
       <Text style={v.subtitle}>Combine metrô, ônibus e caminhada. Encontre o melhor caminho para você.</Text>
       {!mobile&&<View style={v.cityBadge}><Icone name="location-outline" size={17} color="#0069d2"/><Text style={v.cityText}>São Paulo, SP</Text></View>}
     </View>

     <View style={[v.main,mobile&&v.mainMobile]}>
       <View style={[v.sidebar,mobile&&v.sidebarMobile]}>
         <View style={v.searchCard}>
           <Text style={v.searchTitle}>Para onde vamos?</Text>
           <View style={v.modeBar}>
             <Pressable onPress={()=>{setModal("todos");setResultado(null);setErro("");}} style={[v.modeItem,modal==="todos"&&v.modeActive]} accessibilityRole="button" accessibilityState={{selected:modal==="todos"}} aria-pressed={modal==="todos"} accessibilityLabel="Todos os transportes"><Text style={[v.modeText,modal==="todos"&&v.modeTextActive]}>Todos</Text></Pressable>
             {transportes.map(t=><Pressable key={t.id} onPress={()=>{setModal(t.id);setResultado(null);setErro("");}} style={[v.modeItem,modal===t.id&&v.modeActive]} accessibilityRole="button" accessibilityState={{selected:modal===t.id}} aria-pressed={modal===t.id} accessibilityLabel={t.nome}>
               <Icone name={t.icone} size={15} color={modal===t.id?"#0069d2":"#667c92"}/><Text style={[v.modeText,modal===t.id&&v.modeTextActive]}>{t.id==="ferroviario"?"Metrô":t.nome}</Text>
             </Pressable>)}
           </View>
           <View style={v.addresses}>
             <CampoEndereco titulo="ORIGEM" valor={origem} escolhido={origemGeo} mudar={atualizarOrigem} selecionar={e=>{setOrigem(e.nome);setOrigemGeo(e);setResultado(null);}} placeholder="Informe seu ponto de partida"/>
             <View style={v.middleActions}>
               <Pressable onPress={obterPosicao} disabled={localizando} accessibilityState={{busy:localizando}} style={v.smallAction} accessibilityLabel="Usar minha localização">{localizando?<ActivityIndicator size="small" color="#0069d2"/>:<Icone name="locate-outline" color="#0069d2" size={17}/>}</Pressable>
               <Pressable onPress={()=>{setOrigem(destino);setDestino(origem);setOrigemGeo(destinoGeo);setDestinoGeo(origemGeo);setResultado(null);setErro("");}} style={v.smallAction} accessibilityLabel="Inverter origem e destino"><Icone name="swap-vertical-outline" color="#0069d2" size={17}/></Pressable>
             </View>
             <CampoEndereco titulo="DESTINO" valor={destino} escolhido={destinoGeo} mudar={atualizarDestino} selecionar={e=>{setDestino(e.nome);setDestinoGeo(e);setResultado(null);}} placeholder="Para onde você quer ir?"/>
             <View style={{flexDirection:"row",gap:8,flexWrap:"wrap",marginTop:8}}>
               <Pressable onPress={()=>setSelecionarNoMapa(t=>t==="origem"?null:"origem")} accessibilityRole="button" aria-pressed={selecionarNoMapa==="origem"} style={{backgroundColor:selecionarNoMapa==="origem"?"#d5eaff":"#f0f5fa",borderRadius:12,padding:10,flexGrow:1}}>
                 <Text style={{color:"#0069d2",fontSize:11,fontWeight:"600"}}>{selecionarNoMapa==="origem"?"Cancelar origem":"Marcar origem no mapa"}</Text>
               </Pressable>
               <Pressable onPress={()=>setSelecionarNoMapa(t=>t==="destino"?null:"destino")} accessibilityRole="button" aria-pressed={selecionarNoMapa==="destino"} style={{backgroundColor:selecionarNoMapa==="destino"?"#d5eaff":"#f0f5fa",borderRadius:12,padding:10,flexGrow:1}}>
                 <Text style={{color:"#0069d2",fontSize:11,fontWeight:"600"}}>{selecionarNoMapa==="destino"?"Cancelar destino":"Marcar destino no mapa"}</Text>
               </Pressable>
             </View>
           </View>
           <View style={{marginTop:15,gap:9}}>
             <Text style={{fontSize:12,fontWeight:"600",color:"#445b74"}}>Preferências de mobilidade</Text>
             <Pressable {...tecladoPreferencia("caminhada")} onPress={()=>mudarPreferencia("caminhada")} accessibilityRole="checkbox" accessibilityState={{checked:menosCaminhada}} aria-checked={menosCaminhada} accessibilityLabel="Priorizar menos caminhada" style={{flexDirection:"row",alignItems:"center",gap:9,minHeight:48}}>
               <Icone name={menosCaminhada?"checkbox":"square-outline"} size={20} color="#0069d2"/>
               <Text style={{color:"#425a73",fontSize:12}}>Priorizar menos caminhada</Text>
             </Pressable>
             <Pressable {...tecladoPreferencia("escadas")} onPress={()=>mudarPreferencia("escadas")} accessibilityRole="checkbox" accessibilityState={{checked:evitarEscadas}} aria-checked={evitarEscadas} accessibilityLabel="Preciso de percurso sem escadas" style={{flexDirection:"row",alignItems:"center",gap:9,minHeight:48}}>
               <Icone name={evitarEscadas?"checkbox":"square-outline"} size={20} color="#0069d2"/>
               <Text style={{color:"#425a73",fontSize:12}}>Preciso de percurso sem escadas</Text>
             </Pressable>
             {evitarEscadas&&<Text accessibilityLiveRegion="polite" style={{color:"#855f2f",fontSize:13,lineHeight:19}}>Só podemos recomendar um percurso sem degraus quando seus acessos estiverem confirmados. Esses dados ainda não estão disponíveis para as rotas reais.</Text>}
           </View>
           <Pressable onPress={planejar} disabled={carregando} style={v.searchButton} accessibilityRole="button">
             {carregando?<ActivityIndicator color="#fff" size="small"/>:<Icone name="navigate-outline" size={18} color="#fff"/>}
             <Text style={v.searchButtonText}>{carregando?"Calculando...":"Encontrar trajeto"}</Text>
             <Icone name="arrow-forward-outline" size={18} color="#fff"/>
           </Pressable>
           {!!erro&&<View style={v.warning}><Icone name="information-circle-outline" size={17} color="#94602c"/><Text accessibilityRole="alert" accessibilityLiveRegion="polite" style={v.warningText}>{erro}</Text></View>}
         </View>

       </View>

       <View testID="painel-mapa" style={[v.mapCard,mobile&&v.mapCardMobile]}>
         <View style={v.mapHeader}><Text style={v.mapTitle}>Mapa do trajeto</Text><View style={v.mapBadge}><Icone name="map-outline" size={15} color="#0069d2"/><Text style={v.mapBadgeText}>Mapa interativo</Text></View></View>
         <MapaPreview url={preview} pontos={pontos} trajeto={resultado?.trajeto} trechos={resultado?.trechos} height={mobile?390:680} pickMode={selecionarNoMapa} onMapPick={marcarNoMapa}/>
         <View style={v.mapBottom}>
           <Icone name="information-circle-outline" color="#63778c" size={17}/>
           <Text style={v.mapBottomText}>{resultado?"Trajeto calculado a partir dos dados de "+resultado.fonte+". Consulte as etapas e confira horários antes de sair.":"Selecione origem e destino e clique em Encontrar trajeto. O percurso só aparece quando o provedor retornar a geometria real."}</Text>
         </View>
       </View>

       <View testID="painel-rotas" style={[v.routesPanel,mobile&&v.routesPanelMobile]}>
         <View style={v.resultsHeader}><Text style={v.resultsTitle}>Trajetos sugeridos</Text><Icone name="options-outline" size={20} color="#667c92"/></View>
         <View style={v.departure}><Icone name="time-outline" size={15} color="#667c92"/><Text style={v.departureText}>Rota calculada</Text><Text style={v.departureCount}>{resultado?(alternativas.length===1?"1 itinerário":alternativas.length+" itinerários"):"Aguardando busca"}</Text></View>
         {!!respostaRotas?.aviso_alternativas&&<Text style={s.hint}>{respostaRotas.aviso_alternativas}</Text>}
         {alternativas.length>1&&<Text style={s.hint}>{respostaRotas?.modal==="ape"?"A ordem considera o tempo estimado de caminhada.":respostaRotas?.priorizou_menos_caminhada
           ?"A ordem combina tempo estimado e distância a pé, com maior prioridade para menos caminhada."
           :"A ordem combina tempo estimado e distância a pé."}</Text>}
         {alternativas.length>1&&<View style={{gap:6}}>
           <Text style={s.hint}>Destaques entre as opções exibidas. Uma rota pode reunir vantagens. Menos caminhada não confirma acessibilidade.</Text>
           {comparacao.avisos.map(aviso=><Text key={aviso} style={s.hint}>{aviso}</Text>)}
         </View>}
         {alternativas.length>1&&<View style={{gap:8,marginVertical:12}}>
           {alternativas.map((rota,i)=><Pressable key={i} accessibilityLabel={"Selecionar rota "+(i+1)} aria-pressed={indiceRota===i}
             aria-describedby={"resumo-rota-"+i} accessibilityHint={["Tempo estimado: "+rota.tempo_min+" minutos",textoCaminhada(rota.caminhada_m),textoTrocas(rota.trechos),textoTarifa(rota),...(rota.tarifa_centavos==null&&rota.estimativa_tarifa?.status==="estimativa"?rota.estimativa_tarifa.cenarios.map(c=>c.pagamento+": R$ "+(c.centavos/100).toFixed(2).replace(".",",")+" estimados"):[])].join(". ")}
             onPress={()=>{setIndiceRota(i);setAvisoExportacao("");}} style={{padding:12,borderWidth:2,borderColor:indiceRota===i?"#0069d2":"#bbcbdc",borderRadius:12}}>
             {comparacao.destaques[i]?.map(destaque=><Text key={destaque} style={{color:"#124e73",fontWeight:"700"}}>{destaque}</Text>)}
             <Text style={{fontSize:20,fontWeight:"700",color:"#172f50"}}>{"Rota "+(i+1)+(indiceRota===i?" · Selecionada":"")}</Text>
             <View nativeID={"resumo-rota-"+i} style={{gap:6,marginTop:8}}>
               <Text style={{fontSize:18,lineHeight:26,color:"#172f50"}}>{"Tempo estimado: "+rota.tempo_min+" min"}</Text>
               <Text style={{fontSize:18,lineHeight:26,color:"#172f50"}}>{textoCaminhada(rota.caminhada_m)}</Text>
               <Text style={{fontSize:18,lineHeight:26,color:"#172f50"}}>{textoTrocas(rota.trechos)}</Text>
               <Text style={{fontSize:18,lineHeight:26,color:"#172f50"}}>{"Custo: "+textoTarifa(rota)}</Text>
               {rota.tarifa_centavos==null&&rota.estimativa_tarifa?.status==="estimativa"&&rota.estimativa_tarifa.cenarios.map(c=>
                 <Text key={c.pagamento} style={{fontSize:18,lineHeight:26,color:"#172f50"}}>{c.pagamento+": R$ "+(c.centavos/100).toFixed(2).replace(".",",")+" (estimativa)"}</Text>)}
             </View>
             <Text style={{fontSize:16,lineHeight:24,marginTop:8,color:"#334c63"}}>{(rota.trechos||[]).map(t=>t.linha||nomeModal(t.modal)).join(" → ")}</Text>

           </Pressable>)}
         </View>}
         {resultado?<View style={v.recommended}>
            <Text style={v.recommendedBadge}>{"TRAJETO DISPONÍVEL · "+(resultado.modal==="onibus"?"ÔNIBUS":resultado.modal==="ferroviario"?"METRÔ / TREM":resultado.modal==="todos"?"TRANSPORTE PÚBLICO":"A PÉ")}</Text>
            <View style={v.recommendedTop}><Text style={v.duration}>{resultado.tempo_min} min</Text><Text style={v.fare}>{textoTarifa(resultado)}</Text></View>
            <Text style={v.routeSequenceText}>Fonte: Transitous / OpenStreetMap · Horários estimados</Text>
            <Text style={{fontSize:18,lineHeight:26,color:"#172f50"}}>{textoTrocas(resultado.trechos)}</Text>
            <View style={v.itineraryHeader}>
              <Text style={v.itineraryHeading}>Etapas da viagem</Text>
              <Text style={v.itineraryCount}>{(resultado.trechos||[]).length} etapas</Text>
            </View>
            {(resultado.trechos||[]).map((t,i)=>{
              const walk=t.modal==="WALK";
              const caminhoIndefinido=walk&&(t.geometria_sem_deslocamento===true||new Set(t.trajeto.map(p=>JSON.stringify(p))).size<2);
              const bus=t.modal==="BUS";
              const rail=!walk&&!bus;
              const cor=walk?"#5F6D7E":bus?"#0071e3":t.cor_linha||"#7155c8";
              const nome=nomeModal(t.modal);
              const de=nomeLocal(t.de), para=nomeLocal(t.para);
              return <View key={i} style={{marginTop:12,paddingLeft:12,borderLeftWidth:5,borderLeftColor:cor,paddingVertical:5}}>
                <View style={{flexDirection:"row",alignItems:"center",gap:7,flexWrap:"wrap"}}>
                  <View style={{backgroundColor:cor,borderRadius:6,paddingVertical:4,paddingHorizontal:7}}>
                    <Text style={{color:"#fff",fontWeight:"700",fontSize:11}}>{nome}</Text>
                  </View>
                  <Text style={{color:"#1d2633",fontWeight:"700",fontSize:13,flexShrink:1}}>
                    {walk?(caminhoIndefinido?"Etapa a conferir":"Caminhar"):t.linha|| (bus?"Linha de ônibus não informada":"Linha ferroviária não informada")}
                  </Text>
                  <Text style={{color:"#60768f",fontSize:11}}>{t.tempo_min} min</Text>
                </View>
                <Text numberOfLines={mostrarDetalhes?undefined:3} style={{color:"#526a82",fontSize:12,marginTop:6,lineHeight:18}}>
                  {walk?(caminhoIndefinido?"Confira a ligação entre "+de+" e "+para:"Caminhe de "+de+" até "+para):bus?"Pegue o ônibus em "+de+" e desça em "+para:"Embarque em "+de+" e desça em "+para}
                </Text>
                {(t.aviso_geometria||caminhoIndefinido)&&<Text style={s.hint}>{t.aviso_geometria||"O provedor não definiu um caminho entre pontos distintos. Confira o local; isto não confirma passagem sem degraus."}</Text>}
                {!!t.destino_linha&&<Text numberOfLines={2} style={{color:"#60768f",fontSize:11,marginTop:4}}>Sentido {t.destino_linha}</Text>}
                {rail&&t.paradas&&t.paradas.length>2&&mostrarDetalhes&&<Text style={{color:"#60768f",fontSize:11,marginTop:4}}>Estações: {t.paradas.map(p=>p.nome).join(" · ")}</Text>}
              </View>;
            })}
            <Pressable onPress={()=>setMostrarDetalhes(x=>!x)} style={v.detailsToggle} accessibilityRole="button" aria-expanded={mostrarDetalhes}>
              <Text style={v.detailsToggleText}>{mostrarDetalhes?"Ocultar estações intermediárias":"Ver estações intermediárias"}</Text>
              <Icone name={mostrarDetalhes?"chevron-up":"chevron-down"} color="#0069d2" size={15}/>
            </Pressable>
            {resultado.caminhada_m!==null&&resultado.caminhada_m!==undefined&&resultado.modal!=="ape"&&<View style={{marginTop:9,padding:10,backgroundColor:resultado.caminhada_longa?"#FFF2DE":"#EDF5FC",borderRadius:10}}>
              <Text style={{color:resultado.caminhada_longa?"#87521A":"#234C77",fontWeight:"600",fontSize:12}}>
                {"Caminhada total: "+(resultado.caminhada_m>=1000?(resultado.caminhada_m/1000).toFixed(1).replace(".",",")+" km":resultado.caminhada_m+" m")}
                {resultado.caminhada_longa?" · Atenção: trecho longo a pé":""}
              </Text>
            </View>}
            {resultado.acessibilidade&&<View style={{marginTop:12,padding:10,backgroundColor:"#FFF7E8",borderRadius:9}}>
              <Text style={{fontSize:11,color:"#825c24",lineHeight:17}}>Acessibilidade não verificada: {resultado.acessibilidade.aviso}</Text>
            </View>}
            {resultado.tarifa_centavos==null&&resultado.estimativa_tarifa?.status==="estimativa"&&<View style={{padding:12,backgroundColor:"#EDF5FC",borderRadius:10}}>
              <Text style={s.dropText}>Estimativas para esta viagem</Text>
              {resultado.estimativa_tarifa.cenarios.map(c=><Text key={c.pagamento}>{c.pagamento+": R$ "+(c.centavos/100).toFixed(2).replace(".",",")}</Text>)}
              <Text style={s.hint}>{resultado.estimativa_tarifa.aviso}</Text>
              <Text style={s.hint}>Fonte {resultado.estimativa_tarifa.rotulo_fonte||"SPTrans"} · conferida em {resultado.estimativa_tarifa.consultada_em}</Text>
            </View>}
            {resultado.tarifa_centavos==null&&resultado.estimativa_tarifa?.status!=="estimativa"&&<Text style={s.hint}>{resultado.estimativa_tarifa?.aviso||"O provedor não informou uma tarifa completa para esta viagem."} Custo desconhecido não significa gratuidade.</Text>}
            {Platform.OS==="web"&&<View style={{marginTop:14,gap:8}}>
              <Text style={s.hint}>O arquivo contém o percurso e suas coordenadas. Compartilhe somente com quem fará a avaliação.</Text>
              <Pressable accessibilityLabel="Exportar trajeto para avaliação" onPress={exportarTrajeto}
                style={{padding:14,borderWidth:1,borderColor:"#1767ad",borderRadius:10}}>
                <Text style={{color:"#145a94",fontWeight:"700"}}>Exportar trajeto para avaliação</Text>
              </Pressable>
              {!!avisoExportacao&&<Text aria-live="polite" style={s.hint}>{avisoExportacao}</Text>}
            </View>}
            <Text style={v.routeDisclaimer}>{resultado.caminhada_longa?"Atenção: avalie uma alternativa com menos caminhada. ":""}Os horários e tarifas podem mudar. Consulte o operador antes de viajar.</Text>
          </View>:<View style={v.emptyResults}><Icone name="git-compare-outline" size={27} color="#8ba2bd"/><Text style={v.emptyResultsTitle}>Seu trajeto aparecerá aqui</Text><Text style={v.emptyResultsCopy}>Selecione endereços sugeridos e um modo de transporte para consultar as opções disponíveis. As rotas são consultadas em serviços externos e podem não estar disponíveis em alguns horários e locais.</Text></View>}
       </View>
     </View>

     <View style={v.labSection}>
       <Pressable onPress={()=>setMostrarLaboratorio(x=>!x)} accessibilityRole="button" aria-expanded={mostrarLaboratorio} style={v.labToggle}>
         <View style={{flexDirection:"row",alignItems:"center",gap:9}}><Icone name="flask-outline" color="#56739a" size={18}/><Text style={v.labToggleText}>Laboratório acadêmico de rotas e tarifas</Text></View>
         <Icone name={mostrarLaboratorio?"chevron-up-outline":"chevron-down-outline"} color="#56739a" size={18}/>
       </Pressable>
       {mostrarLaboratorio&&<View style={v.demoPanel}>
           <View style={v.demoHead}><Icone name="flask-outline" color="#0069d2" size={21}/><Text style={v.demoTitle}>Laboratório de rotas e tarifas</Text></View>
           <Text style={v.demoDescription}>Teste o algoritmo do grupo com uma rede fictícia. Os horários, trajetos e preços desta simulação não representam o transporte real.</Text>
           <Pressable style={v.demoButton} onPress={executarDemo} disabled={demoCarregando} accessibilityRole="button">
             {demoCarregando?<ActivityIndicator color="#fff" size="small"/>:<Icone name="play-outline" color="#fff" size={17}/>}
             <Text style={v.demoButtonText}>{demoCarregando?"Executando...":"Executar simulação"}</Text>
           </Pressable>
           {!!demoErro&&<Text style={v.demoError}>{demoErro}</Text>}
           {demo&&<View style={v.demoResults}>
             <Text style={v.demoLabel}>RESULTADOS SIMULADOS · NÃO OFICIAIS</Text>
             <Text style={v.demoDetail}>Cenário acadêmico: 09/11/2026, 08:00 · {demo.resultado.rotas.length} alternativas</Text>
             {demo.resultado.rotas.map((rota,i)=><View style={v.demoRoute} key={i}>
               <View style={v.demoRouteHeader}><Text style={v.demoRouteTitle}>Alternativa {rota.ordem||i+1}</Text><Text style={v.demoMinutes}>{rota.tempo_total_min} min</Text></View>
               <Text style={v.demoDetail}>{rota.saida} – {rota.chegada} · {rota.baldeacoes} baldeação(ões)</Text>
               <Text style={v.demoCost}>{rota.custo.confirmado&&rota.custo.centavos!==null?"Tarifa simulada: R$ "+(rota.custo.centavos/100).toFixed(2).replace(".",","):"Tarifa não confirmada"}</Text>
               <Text style={v.demoDetail}>{rota.trechos.filter(t=>t.tipo==="transporte").map(t=>t.linha||t.modal||"Transporte").join(" · ")||"Somente caminhada"}</Text>
             </View>)}
             {!!demo.aviso&&<Text style={v.demoDetail}>{demo.aviso}</Text>}
           </View>}
         </View>}
     </View>

     <View style={v.assistant}>
       <View style={v.assistantHeader}>
         <View style={v.assistantHeaderLeft}><Icone name="chatbubble-ellipses-outline" color="#0069d2" size={23}/><View style={{flex:1}}><Text style={v.assistantTitle}>Pergunte ao agente de IA</Text><Text style={v.assistantSubtitle}>Tire dúvidas e consulte trajetos reais com origem e destino selecionados</Text></View></View>
         <Text style={v.assistantTag}>ASSISTENTE CIDADÃO</Text>
       </View>
       <View style={v.suggestions}>{sugestoesChat.map(t=><Pressable key={t} style={v.suggestion} onPress={()=>perguntar(t)}><Text style={v.suggestionText}>{t}</Text></Pressable>)}</View>
       <ScrollView style={v.chatHistory} nestedScrollEnabled><View style={{gap:10}}>{chat.length===0?<Text style={v.chatEmpty}>Pergunte sobre mobilidade ou peça um trajeto. Para calcular uma viagem, selecione origem e destino no planejador.</Text>:chat.map((m,i)=><View key={i} style={[v.chatBubble,m.autor==="pessoa"?v.chatBubbleUser:v.chatBubbleAi]}><Text style={[v.chatBubbleText,m.autor==="pessoa"&&{color:"#fff"}]}>{m.texto}</Text>{!!m.fonte&&<Text style={v.chatSource}>{m.fonte}</Text>}{!!m.aviso&&<Text style={v.chatSource}>{m.aviso}</Text>}{!!m.sugestoes?.length&&<View style={{flexDirection:"row",gap:6,flexWrap:"wrap",marginTop:8}}>{m.sugestoes.map((s,j)=><Pressable key={j} onPress={()=>perguntar(s)} style={v.suggestion}><Text style={v.suggestionText}>{s}</Text></Pressable>)}</View>}</View>)}</View></ScrollView>
       <View style={v.chatInput}><TextInput accessibilityLabel="Pergunta para o agente de IA" value={chatTexto} onChangeText={setChatTexto} placeholder="Escreva sua pergunta..." placeholderTextColor="#9baec2" onSubmitEditing={()=>perguntar()} returnKeyType="send" style={v.chatField}/><Pressable style={v.chatSend} onPress={()=>perguntar()} accessibilityRole="button" accessibilityLabel="Enviar pergunta" disabled={chatCarregando} accessibilityState={{busy:chatCarregando}}>{chatCarregando?<ActivityIndicator color="#fff"/>:<Icone name="send" size={18} color="#fff"/>}</Pressable></View>
       <Text style={v.assistantFootnote}>As rotas são consultadas em dados externos; respostas sobre o aplicativo podem vir de uma base acadêmica. Confirme tarifas, acessibilidade e direitos em fontes oficiais.</Text>
     </View>

     <Text style={v.footer}>Citizen Tech Mobilidade Urbana · FIAP Global Solution 2026 · Indicadores de segurança não verificados; dados de viagens provenientes do Transitous quando disponíveis.</Text>
   </View>
 </ScrollView>;
}

const s=StyleSheet.create({
 autocomplete:{position:"relative",zIndex:10},
 inputLabel:{fontSize:10,fontWeight:"700",color:"#586c80",marginBottom:6,letterSpacing:.8},
 inputWrap:{minHeight:58,borderRadius:14,backgroundColor:"#f0f5fa",flexDirection:"row",alignItems:"center",paddingHorizontal:14,gap:9},
 textInput:{flex:1,fontFamily:fonteInterface,fontSize:13,fontWeight:"500",color:"#1d2633",paddingVertical:10,minWidth:0},
 drop:{backgroundColor:"#fff",borderWidth:1,borderColor:"#c7ddeb",borderRadius:12,marginTop:4,overflow:"hidden",zIndex:20,elevation:5},
 dropItem:{padding:11,flexDirection:"row",gap:8,borderBottomWidth:1,borderBottomColor:"#f0f5fa",alignItems:"center"},
 dropText:{color:"#1d2633",fontSize:13,flex:1},
 hint:{fontSize:11,color:"#71859b",marginTop:5}
});

const v=StyleSheet.create({
 bg:{flex:1,backgroundColor:"#dfefff"},
 page:{minHeight:"100%"},
 nav:{backgroundColor:"rgba(247,251,255,0.90)",minHeight:88,paddingHorizontal:48,paddingVertical:20,borderBottomWidth:1,borderBottomColor:"#bfd6ec",flexDirection:"row",alignItems:"center",gap:30,flexWrap:"wrap"},
 navMobile:{minHeight:68,paddingHorizontal:16,paddingVertical:15,gap:10},navBrand:{fontSize:24,fontWeight:"600",letterSpacing:-1.1,color:"#1d2633"},navBrandMobile:{fontSize:19},navBrandAccent:{fontWeight:"500",color:"#0069d2"},
 navActive:{backgroundColor:"#dcebfa",borderRadius:22,paddingHorizontal:18,paddingVertical:13},navActiveText:{color:"#0069d2",fontSize:14,fontWeight:"600"},navMeta:{fontSize:11,color:"#62758a",marginLeft:"auto"},
 container:{maxWidth:1440,width:"100%",alignSelf:"center",paddingHorizontal:48,paddingBottom:28},
 containerMobile:{paddingHorizontal:16},intro:{minHeight:140,paddingTop:22,justifyContent:"center",position:"relative",paddingBottom:18},introMobile:{paddingTop:24,minHeight:0},
 eyebrow:{color:"#0069d2",fontSize:11,fontWeight:"700",letterSpacing:1.7,marginBottom:12},
 heading:{color:"#1d2633",fontWeight:"700",fontSize:32,letterSpacing:-0.8,lineHeight:43},headingMobile:{fontSize:29,lineHeight:38},
 subtitle:{color:"#586c80",fontSize:15,marginTop:7,lineHeight:22},
 cityBadge:{position:"absolute",right:0,top:70,flexDirection:"row",alignItems:"center",gap:8,backgroundColor:"rgba(255,255,255,.7)",borderRadius:24,paddingHorizontal:16,paddingVertical:13},cityText:{color:"#1d2633",fontSize:13,fontWeight:"500"},
 main:{flexDirection:"row",alignItems:"flex-start",gap:14},mainMobile:{flexDirection:"column"},
 sidebar:{width:272,maxWidth:"100%",flexShrink:0},sidebarMobile:{width:"100%"},
 routesPanel:{width:324,maxWidth:"100%",flexShrink:0,backgroundColor:"rgba(255,255,255,.97)",borderRadius:20,padding:15,borderWidth:1,borderColor:"#d9e6f5"},routesPanelMobile:{width:"100%"},
 searchCard:{backgroundColor:"rgba(255,255,255,.96)",padding:18,borderRadius:20,shadowColor:"#336191",shadowOpacity:.08,shadowRadius:26,elevation:2},
 searchTitle:{fontSize:21,fontWeight:"700",color:"#1d2633",marginBottom:16},
 modeBar:{flexDirection:"row",backgroundColor:"#eef3f8",borderRadius:11,padding:3,gap:0,justifyContent:"space-between",marginBottom:14},
 modeItem:{paddingHorizontal:5,minHeight:34,justifyContent:"center",alignItems:"center",flexDirection:"row",gap:4,borderRadius:10,flexGrow:1},
 modeActive:{backgroundColor:"#fff",shadowColor:"#336191",shadowOpacity:.08,shadowRadius:4,elevation:1},
 modeText:{fontSize:12,color:"#586c80",fontWeight:"500"},modeTextActive:{fontWeight:"600",color:"#0069d2"},
 addresses:{gap:7},middleActions:{alignSelf:"flex-end",flexDirection:"row",gap:7,marginVertical:1},
 smallAction:{borderWidth:1,borderColor:"#d2e2f1",backgroundColor:"#fff",height:32,width:36,borderRadius:16,alignItems:"center",justifyContent:"center"},
 searchButton:{marginTop:17,backgroundColor:"#0071e3",borderRadius:24,minHeight:48,flexDirection:"row",justifyContent:"center",alignItems:"center",gap:11},
 searchButtonText:{color:"#fff",fontSize:14,fontWeight:"700"},
 warning:{marginTop:12,backgroundColor:"#fff7e9",borderRadius:10,padding:10,flexDirection:"row",gap:8,alignItems:"center"},
 warningText:{flex:1,fontSize:12,color:"#94602c",lineHeight:18},
 resultsHeader:{marginTop:2,marginBottom:11,flexDirection:"row",alignItems:"center",justifyContent:"space-between"},resultsTitle:{fontWeight:"700",color:"#1d2633",fontSize:18},
 departure:{flexDirection:"row",alignItems:"center",gap:7,marginBottom:14},departureText:{fontSize:12,color:"#586c80"},departureCount:{marginLeft:"auto",fontSize:12,color:"#586c80"},
 recommended:{backgroundColor:"#f9fcff",borderRadius:15,borderWidth:1,borderColor:"#d4e4f5",padding:14,shadowColor:"#336191",shadowOpacity:.08,shadowRadius:16,elevation:2},
 recommendedBadge:{color:"#0069d2",fontWeight:"700",fontSize:10,letterSpacing:1},
 recommendedTop:{flexDirection:"row",justifyContent:"space-between",alignItems:"center",marginTop:8,flexWrap:"wrap",gap:5},duration:{fontWeight:"700",fontSize:26,color:"#1d2633"},fare:{fontWeight:"600",fontSize:14,color:"#1d2633"},
 routeSequence:{flexDirection:"row",alignItems:"center",gap:9,marginTop:10},routeSequenceText:{color:"#586c80",fontSize:12},
 routeDisclaimer:{color:"#667c92",fontSize:11,marginTop:8},
 emptyResults:{backgroundColor:"rgba(255,255,255,.86)",borderRadius:24,minHeight:200,padding:23,justifyContent:"center",alignItems:"center",gap:10},
 emptyResultsTitle:{fontWeight:"600",color:"#1d2633",fontSize:14},emptyResultsCopy:{color:"#667c92",fontSize:12,textAlign:"center",lineHeight:19},
 mapCard:{backgroundColor:"#eff5fb",borderRadius:20,padding:12,flexGrow:1,flexShrink:1,flexBasis:0,minWidth:0,borderWidth:1,borderColor:"rgba(255,255,255,.8)",shadowColor:"#336191",shadowOpacity:.10,shadowRadius:36,elevation:2},
 mapCardMobile:{flexGrow:0,flexShrink:0,flexBasis:"auto",width:"100%"},
 mapHeader:{flexDirection:"row",alignItems:"center",justifyContent:"space-between",marginBottom:13,paddingHorizontal:2},
 mapTitle:{color:"#1d2633",fontSize:18,fontWeight:"700"},mapBadge:{backgroundColor:"#fff",paddingHorizontal:11,paddingVertical:8,borderRadius:16,flexDirection:"row",alignItems:"center",gap:6},mapBadgeText:{color:"#0069d2",fontSize:12,fontWeight:"500"},
 mapBottom:{backgroundColor:"rgba(255,255,255,.88)",borderRadius:15,padding:13,marginTop:12,flexDirection:"row",alignItems:"center",gap:9},
 mapBottomText:{flex:1,fontSize:12,lineHeight:18,color:"#63778c"},
 demoPanel:{marginTop:18,backgroundColor:"#fff",borderRadius:23,padding:18,borderWidth:1,borderColor:"#d2e2f1"},
 demoHead:{flexDirection:"row",gap:9,alignItems:"center"},demoTitle:{fontSize:15,fontWeight:"700",color:"#1d2633",flex:1},
 demoDescription:{fontSize:12,color:"#667c92",lineHeight:19,marginTop:9},
 demoButton:{backgroundColor:"#0069d2",borderRadius:16,marginTop:13,minHeight:41,flexDirection:"row",alignItems:"center",justifyContent:"center",gap:8},
 demoButtonText:{color:"#fff",fontWeight:"700",fontSize:12},demoError:{color:"#98602a",marginTop:9,fontSize:12},
 demoResults:{marginTop:14,gap:9},demoLabel:{color:"#0069d2",fontSize:10,fontWeight:"700",letterSpacing:.7},
 demoRoute:{padding:12,backgroundColor:"#eef5fd",borderRadius:12,gap:4},
 demoRouteHeader:{flexDirection:"row",justifyContent:"space-between",alignItems:"center",gap:6},demoRouteTitle:{fontSize:12,color:"#1d2633",fontWeight:"700"},
 demoMinutes:{fontSize:16,color:"#0069d2",fontWeight:"700"},demoDetail:{fontSize:11,color:"#667c92",lineHeight:17},
 demoCost:{fontSize:12,color:"#1d2633",fontWeight:"600"},
 itineraryHeader:{marginTop:18,flexDirection:"row",justifyContent:"space-between",alignItems:"center"},
 itineraryHeading:{fontSize:13,fontWeight:"700",color:"#253750"},
 itineraryCount:{fontSize:11,color:"#657b94"},
 detailsToggle:{marginTop:10,paddingVertical:10,flexDirection:"row",justifyContent:"center",alignItems:"center",gap:6,borderTopWidth:1,borderTopColor:"#e0eafa"},
 detailsToggleText:{fontWeight:"600",fontSize:11,color:"#0069d2"},
 labSection:{marginTop:18},
 labToggle:{backgroundColor:"#f4f8fe",borderWidth:1,borderColor:"#cfdff1",borderRadius:12,paddingHorizontal:18,paddingVertical:14,flexDirection:"row",alignItems:"center",justifyContent:"space-between"},
 labToggleText:{fontSize:13,fontWeight:"600",color:"#56739a"},
 assistant:{marginTop:24,backgroundColor:"rgba(255,255,255,.93)",borderRadius:25,padding:24,shadowColor:"#336191",shadowOpacity:.07,shadowRadius:20,elevation:1},
 assistantHeader:{flexDirection:"row",justifyContent:"space-between",alignItems:"center",flexWrap:"wrap",gap:12},
 assistantHeaderLeft:{flexDirection:"row",alignItems:"center",gap:11,flex:1},
 assistantTitle:{fontSize:19,fontWeight:"700",color:"#1d2633"},assistantSubtitle:{fontSize:12,color:"#586c80",marginTop:4},
 assistantTag:{fontWeight:"700",fontSize:10,letterSpacing:1,color:"#0069d2"},
 suggestions:{flexDirection:"row",gap:8,flexWrap:"wrap",marginTop:17},suggestion:{borderRadius:18,paddingHorizontal:13,paddingVertical:8,backgroundColor:"#e8f2fd"},suggestionText:{color:"#0069d2",fontSize:12,fontWeight:"500"},
 chatHistory:{minHeight:65,maxHeight:230,marginVertical:15},chatEmpty:{fontSize:12,color:"#7388a0",paddingTop:12},
 chatBubble:{borderRadius:18,padding:12,maxWidth:"90%"},chatBubbleUser:{backgroundColor:"#0071e3",alignSelf:"flex-end"},chatBubbleAi:{backgroundColor:"#eaf3fc",alignSelf:"flex-start"},
 chatBubbleText:{color:"#1d2633",fontSize:13,lineHeight:20},chatSource:{color:"#586c80",fontSize:10,marginTop:8},
 chatInput:{flexDirection:"row",alignItems:"center",minHeight:49,backgroundColor:"#f0f5fa",borderRadius:25,paddingLeft:15,paddingRight:5},
 chatField:{flex:1,color:"#1d2633",fontSize:14,paddingVertical:11},chatSend:{height:39,width:39,borderRadius:20,backgroundColor:"#0071e3",alignItems:"center",justifyContent:"center"},
 assistantFootnote:{fontSize:10,color:"#71859b",marginTop:9},
 footer:{marginVertical:22,textAlign:"center",fontSize:11,color:"#667c92"}
});
