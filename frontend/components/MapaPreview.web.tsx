import React, { useEffect, useRef, useState } from "react";
import { Text, View } from "react-native";

type Ponto = {lat:number;lon:number;nome?:string;tipo?:string};
type Trecho = {modal:string;trajeto:number[][];linha?:string|null;cor_linha?:string|null;paradas?:{nome:string;lat:number;lon:number}[]};
type Props = {posicao?:{lat:number;lon:number}|null;seguir?:boolean;url:string;trajeto?:number[][];trechos?:Trecho[];pontos?:Ponto[];height?:number;pickMode?:"origem"|"destino"|null;onMapPick?:(lat:number,lon:number)=>void};

type MapLibreApi = {
 Map: new (options: Record<string, unknown>) => any;
 Marker: new (options: Record<string, unknown>) => any;
 Popup: new (options: Record<string, unknown>) => any;
 NavigationControl: new (options: Record<string, unknown>) => any;
 LngLatBounds: new () => any;
};

const SCRIPT_ID = "citizen-maplibre-script";
const CSS_ID = "citizen-maplibre-css";
const SCRIPT_URL = "https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js";
const CSS_URL = "https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css";
const STYLE_URL = "https://tiles.openfreemap.org/styles/positron";
const corTrecho=(t:Trecho)=>t.modal==="WALK"?"#5F6D7E":t.modal==="BUS"?"#0071e3":
  (t.cor_linha&&/^#[0-9a-f]{6}$/i.test(t.cor_linha)?t.cor_linha:"#7155c8");
const legendaTrecho=(t:Trecho)=>t.modal==="WALK"?"A pé":t.modal==="BUS"?"Ônibus":t.linha||"Metrô / trem";
const geometriaValida=(t:Trecho)=>Array.isArray(t.trajeto)&&t.trajeto.length>=2&&
 t.trajeto.every(p=>Array.isArray(p)&&p.length>=2&&p.slice(0,2).every(Number.isFinite)&&Math.abs(p[0])<=90&&Math.abs(p[1])<=180);

function getMapLibre(): MapLibreApi | undefined {
 return (window as unknown as {maplibregl?:MapLibreApi}).maplibregl;
}

// Estado de renderização observável no próprio elemento do mapa.
// A assinatura representa o GeoJSON enviado à fonte, não uma rota inventada.
function assinaturaRota(features:any[]):string {
 const texto=JSON.stringify(features.map(f=>f.geometry.coordinates));
 let hash=2166136261;
 for(let i=0;i<texto.length;i++)hash=Math.imul(hash^texto.charCodeAt(i),16777619);
 return (hash>>>0).toString(16);
}
let loadingScript: Promise<MapLibreApi> | null = null;
function loadMapLibre(): Promise<MapLibreApi> {
 const loaded = getMapLibre();
 if (loaded) return Promise.resolve(loaded);
 if (loadingScript) return loadingScript;
 loadingScript = new Promise<MapLibreApi>((resolve,reject)=>{
   if (!document.getElementById(CSS_ID)) {
     const css=document.createElement("link");css.id=CSS_ID;css.rel="stylesheet";css.href=CSS_URL;
     document.head.appendChild(css);
   }
   const finish=()=>{const lib=getMapLibre();lib?resolve(lib):reject(new Error("Biblioteca de mapas não carregada."));};
   let script=document.getElementById(SCRIPT_ID) as HTMLScriptElement|null;
   if (!script) {
     script=document.createElement("script");
     script.id=SCRIPT_ID;
     script.src=SCRIPT_URL;
     script.async=true;
     script.onload=finish;
     script.onerror=()=>reject(new Error("Não foi possível baixar a biblioteca MapLibre."));
     document.head.appendChild(script);
   } else {
     script.addEventListener("load",finish,{once:true});
     script.addEventListener("error",()=>reject(new Error("Não foi possível baixar a biblioteca MapLibre.")),{once:true});
   }
 });
 loadingScript.catch(()=>{loadingScript=null;document.getElementById(SCRIPT_ID)?.remove();});
 return loadingScript;
}

/** Usa DOM direto no Expo Web: MapLibre não funciona com segurança em iframe srcDoc. */
export default function MapaPreview({pontos=[],height=365,trajeto=[],trechos=[],pickMode=null,onMapPick,posicao=null,seguir=false}:Props) {
 const containerRef=useRef<HTMLDivElement|null>(null);
 const mapRef=useRef<any>(null);
 const markersRef=useRef<any[]>([]);
 const gpsMarker=useRef<any>(null);
 const pickModeRef=useRef(pickMode);
 const onMapPickRef=useRef(onMapPick);
 pickModeRef.current=pickMode;
 onMapPickRef.current=onMapPick;
 const [erro,setErro]=useState("");
 const [pronto,setPronto]=useState(false);
 const marcas=pontos.filter(p=>Number.isFinite(p.lat)&&Number.isFinite(p.lon));
 const marcadores=JSON.stringify(marcas.map(p=>({lat:p.lat,lon:p.lon,nome:p.nome,tipo:p.tipo})));
 const listaTrechos:Trecho[]=trechos.length?trechos:trajeto.length?[{modal:"WALK",trajeto}]:[];
 const linhas=JSON.stringify(listaTrechos);
 const legenda=Array.from(new Map(listaTrechos.filter(geometriaValida).map(t=>{
   const item={nome:legendaTrecho(t),cor:corTrecho(t)};
   return [item.nome+"|"+item.cor,item] as const;
 })).values());

 useEffect(()=>{
   let active=true;
   let timeout:ReturnType<typeof setTimeout>|null=null;
   setErro("");setPronto(false);
   loadMapLibre().then(lib=>{
     if(!active||!containerRef.current)return;
     if(!lib.Map || !lib.Marker)throw new Error("Biblioteca MapLibre incompleta.");
     const map=new lib.Map({
       container:containerRef.current,
       style:STYLE_URL,
       center:[-46.6333,-23.5505],
       zoom:12.5,
       attributionControl:true
     });
     mapRef.current=map;
     map.addControl(new lib.NavigationControl({showCompass:false}),"top-right");
     map.on("click",(event:{lngLat:{lat:number;lng:number}})=>{
       if(pickModeRef.current&&onMapPickRef.current){
         onMapPickRef.current(event.lngLat.lat,event.lngLat.lng);
       }
     });
     map.on("load",()=>{
       if(!active)return;
       setPronto(true);setErro("");
       map.resize();
     });
     map.on("idle",()=>{
       if(!active||!containerRef.current)return;
       const el=containerRef.current;
       try{
         // A base deve ter feições efetivamente renderizadas, além do canvas.
         const base=map.queryRenderedFeatures().some((f:any)=>f.source!=="citizen-route"&&f.source!=="citizen-route-stations");
         el.dataset.mapReady=map.isStyleLoaded()&&map.areTilesLoaded()&&base?"true":"false";
         const fonte=map.getSource("citizen-route");
         const dados=fonte?.serialize()?.data;
         const features=Array.isArray(dados?.features)?dados.features:[];
         el.dataset.routeFeatures=String(features.length);
         el.dataset.routeFingerprint=assinaturaRota(features);
         el.dataset.routeRendered=String(map.getLayer("citizen-route-line")?
           map.queryRenderedFeatures(undefined,{layers:["citizen-route-line"]}).length:0);
       }catch(e){
         el.dataset.mapReady="false";
         el.dataset.routeRendered="0";
         console.warn("Não foi possível conferir o estado do mapa:",e);
       }
     });
     map.on("error",(event:{error?:{message?:string}})=>{
       if(active&&!map.loaded())setErro("Falha ao carregar o Positron. Confira sua conexão e o acesso ao OpenFreeMap. "+(event?.error?.message||""));
     });
     timeout=setTimeout(()=>{
       if(active&&!map.loaded())setErro("O mapa não carregou. Confira no navegador se o OpenFreeMap e o MapLibre estão acessíveis.");
     },12000);
   }).catch(e=>{if(active)setErro(e instanceof Error?e.message:"Erro ao iniciar o mapa.");});
   return ()=>{
     active=false;
     if(timeout)clearTimeout(timeout);
     markersRef.current.forEach(marker=>marker.remove());markersRef.current=[];
     gpsMarker.current?.remove();gpsMarker.current=null;
     mapRef.current?.remove();mapRef.current=null;
   };
 },[]);

 // O mapa usa um canvas próprio: acompanhe mudanças reais do painel,
 // inclusive as que não disparam resize na janela.
 useEffect(()=>{
   const container=containerRef.current;
   if(!pronto||!container||!mapRef.current)return;
   const ajustar=()=>mapRef.current?.resize();
   ajustar();
   if(typeof ResizeObserver==="undefined")return;
   const observer=new ResizeObserver(ajustar);
   observer.observe(container);
   return ()=>observer.disconnect();
 },[pronto,height]);

 useEffect(()=>{
   if(!pronto||!mapRef.current)return;
   let cancelled=false;
   loadMapLibre().then(lib=>{
     if(cancelled||!mapRef.current)return;
     markersRef.current.forEach(marker=>marker.remove());markersRef.current=[];
     const bounds=new lib.LngLatBounds();
     const lista=JSON.parse(marcadores) as Ponto[];
     lista.forEach(p=>{
       const destino=p.tipo==="destino";
       const el=document.createElement("div");
       el.textContent=destino?"B":"A";
       Object.assign(el.style,{
         display:"flex",alignItems:"center",justifyContent:"center",
         width:"30px",height:"30px",boxSizing:"border-box",border:"3px solid white",
         borderRadius:"50%",background:destino?"#405fc7":"#0071e3",
         color:"#fff",fontSize:"12px",fontWeight:"800",boxShadow:"0 3px 9px rgba(25,74,135,.27)"
       });
       const marker=new lib.Marker({element:el,anchor:"center"})
         .setLngLat([p.lon,p.lat])
         .setPopup(new lib.Popup({offset:18}).setText(p.nome||(destino?"Destino":"Origem")))
         .addTo(mapRef.current);
       markersRef.current.push(marker);
       bounds.extend([p.lon,p.lat]);
     });
     const temRota=JSON.parse(linhas).some((t:Trecho)=>Array.isArray(t.trajeto)&&t.trajeto.length>=2);
     if(!temRota){
       if(lista.length===1)mapRef.current.jumpTo({center:bounds.getCenter(),zoom:15});
       else if(lista.length>1)mapRef.current.fitBounds(bounds,{padding:65,maxZoom:16,duration:0});
     }
     mapRef.current.resize();
   }).catch(e=>{if(!cancelled)setErro(e instanceof Error?e.message:"Falha ao marcar endereços.");});
   return ()=>{cancelled=true;};
 },[marcadores,linhas,pronto]);

 useEffect(()=>{
   const map=mapRef.current;
   if(!pronto||!map)return;
   const lista=JSON.parse(linhas) as Trecho[];
   if(containerRef.current){
     containerRef.current.dataset.routeRendered="0";
     delete containerRef.current.dataset.routeFingerprint;
   }
   const id="citizen-route";
   const featureList=lista.flatMap((t,i)=>{
     if(!geometriaValida(t))return [];
     const coords=t.trajeto.map(p=>[p[1],p[0]]);
     if(coords.length<2)return [];
     const rotulo=t.modal==="WALK"?"A pé":t.modal==="BUS"?"Ônibus"+(t.linha?" · "+t.linha:""):"Metrô / trem"+(t.linha?" · "+t.linha:"");
     return [{type:"Feature",properties:{cor:corTrecho(t),rotulo,index:i,ape:t.modal==="WALK"},geometry:{type:"LineString",coordinates:coords}}];
   });
   const stationList=lista.flatMap(t=>(t.paradas||[]).filter(p=>Number.isFinite(p.lat)&&Number.isFinite(p.lon)).map(p=>({type:"Feature",properties:{nome:p.nome,cor:corTrecho(t)},geometry:{type:"Point",coordinates:[p.lon,p.lat]}})));
   const data={type:"FeatureCollection",features:featureList};
   const stationData={type:"FeatureCollection",features:stationList};
   if(lista.length>0&&featureList.length===0){
     setErro("O itinerário foi calculado, mas o provedor não enviou coordenadas de percurso para desenhar no mapa.");
   }else setErro("");
   const apply=()=>{
     if(!map.isStyleLoaded())return;
     try{
       if(map.getSource(id))map.getSource(id).setData(data);
       else map.addSource(id,{type:"geojson",data});
       if(!map.getLayer(id+"-stroke"))map.addLayer({id:id+"-stroke",type:"line",source:id,layout:{"line-join":"round","line-cap":"round"},paint:{"line-color":"#fff","line-width":9,"line-opacity":0.9}});
       if(!map.getLayer(id+"-line"))map.addLayer({id:id+"-line",type:"line",source:id,layout:{"line-join":"round","line-cap":"round"},paint:{"line-color":["get","cor"],"line-width":5,"line-opacity":0.95}});
       if(!map.getLayer(id+"-walk"))map.addLayer({id:id+"-walk",type:"line",source:id,filter:["==",["get","ape"],true],layout:{"line-join":"round","line-cap":"round"},paint:{"line-color":"#5F6D7E","line-width":5,"line-dasharray":[1.2,1.2]}});
       // Labels never block rendering the line: styles can lack a font family.
       try{
         if(!map.getLayer(id+"-modal-labels"))map.addLayer({id:id+"-modal-labels",type:"symbol",source:id,
           layout:{"symbol-placement":"line","text-field":["get","rotulo"],"text-size":12,"text-font":["Noto Sans Regular"],"symbol-spacing":200,"text-optional":true},
           paint:{"text-color":"#183e67","text-halo-color":"#fff","text-halo-width":2}});
       }catch(labelError){console.warn("Rótulos indisponíveis:",labelError);}
       if(map.getSource(id+"-stations"))map.getSource(id+"-stations").setData(stationData);
       else map.addSource(id+"-stations",{type:"geojson",data:stationData});
       if(!map.getLayer(id+"-stations"))map.addLayer({id:id+"-stations",type:"circle",source:id+"-stations",paint:{"circle-radius":5,"circle-color":["get","cor"],"circle-stroke-width":2,"circle-stroke-color":"#fff"}});
       try{
         if(!map.getLayer(id+"-stations-labels"))map.addLayer({id:id+"-stations-labels",type:"symbol",source:id+"-stations",layout:{"text-field":["get","nome"],"text-size":11,"text-font":["Noto Sans Regular"],"text-offset":[0,1.1],"text-anchor":"top","text-optional":true},paint:{"text-color":"#244263","text-halo-color":"#fff","text-halo-width":1.5}});
       }catch(stationError){console.warn("Nomes das paradas indisponíveis:",stationError);}
       if(featureList.length){
         const bounds=new (getMapLibre()!).LngLatBounds();
         featureList.forEach(f=>f.geometry.coordinates.forEach(p=>bounds.extend(p)));
         if(!bounds.isEmpty())map.fitBounds(bounds,{padding:65,maxZoom:15,duration:350});
       }
       map.resize();
     }catch(error){
       console.error("Falha ao renderizar rota no Positron:",error);
       setErro("A rota foi calculada, mas falhou ao ser desenhada. Abra F12 > Console para identificar a camada com erro.");
     }
   };
   // Atualizar uma vez por mudança; não registrar um ciclo de styledata que se realimenta ao alterar fontes.
   if(map.isStyleLoaded())apply();
   else map.once("idle",apply);
   return ()=>{map.off("idle",apply);};
 },[linhas,pronto]);

 useEffect(()=>{
   const map=mapRef.current, lib=getMapLibre();
   if(!pronto||!map||!lib)return;
   if(!posicao){gpsMarker.current?.remove();gpsMarker.current=null;return;}
   if(!gpsMarker.current){
     const el=document.createElement("div");
     el.setAttribute("aria-label","Sua localização atual");
     Object.assign(el.style,{width:"20px",height:"20px",border:"3px solid white",boxSizing:"border-box",background:"#0071e3",borderRadius:"50%",boxShadow:"0 0 0 9px rgba(0,113,227,.22)"});
     gpsMarker.current=new lib.Marker({element:el,anchor:"center"}).setLngLat([posicao.lon,posicao.lat]).addTo(map);
   }else gpsMarker.current.setLngLat([posicao.lon,posicao.lat]);
   if(seguir)map.easeTo({center:[posicao.lon,posicao.lat],zoom:Math.max(map.getZoom(),16),duration:450});
 },[pronto,posicao?.lat,posicao?.lon,seguir,linhas]);
 return <View style={{height,width:"100%",borderRadius:18,overflow:"hidden",backgroundColor:"#eff3f7",position:"relative"}}>
   {React.createElement("div",{
     ref:containerRef,
     "aria-label":"Mapa OpenFreeMap Positron",
     "data-testid":"mapa-real",
     style:{width:"100%",height:"100%",cursor:pickMode?"crosshair":"grab"}
   })}
   <View pointerEvents="none" style={{position:"absolute",top:15,left:15,backgroundColor:"rgba(255,255,255,.95)",paddingHorizontal:12,paddingVertical:9,borderRadius:12}}>
     <Text style={{color:"#37516b",fontWeight:"700",fontSize:12}}>OpenFreeMap · Positron</Text>
   </View>
   {legenda.length>0&&<View pointerEvents="none" style={{position:"absolute",top:54,left:14,backgroundColor:"rgba(255,255,255,.96)",borderRadius:10,padding:9,gap:5}}>
     {legenda.map(item=><View key={item.nome+"|"+item.cor} style={{flexDirection:"row",alignItems:"center",gap:6}}>
       <View style={{height:4,width:20,backgroundColor:item.cor,borderRadius:3}}/>
       <Text style={{fontSize:11,fontWeight:"700",color:"#244263"}}>{item.nome}</Text>
     </View>)}
   </View>}
   {!!pickMode&&<View pointerEvents="none" style={{position:"absolute",left:14,right:14,bottom:18,backgroundColor:"#e8f3ff",padding:12,borderRadius:10,borderWidth:1,borderColor:"#afcdf0"}}><Text style={{color:"#12568c",fontSize:12,fontWeight:"700"}}>{"Clique no mapa para marcar "+(pickMode==="origem"?"a origem":"o destino")}</Text></View>}
   {!!erro&&<View style={{position:"absolute",left:14,right:14,bottom:18,backgroundColor:"#fff4e9",padding:12,borderRadius:10,borderWidth:1,borderColor:"#f3d4b6"}}>
      <Text style={{color:"#8f4e22",fontSize:12}}>{erro}</Text>
   </View>}
 </View>;
}
