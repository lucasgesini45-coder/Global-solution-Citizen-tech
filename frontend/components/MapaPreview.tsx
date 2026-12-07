import React,{useEffect,useRef,useMemo} from "react";
import { View } from "react-native";
import WebView from "react-native-webview";

type Ponto={lat:number;lon:number;nome?:string;tipo?:string};
type Trecho={modal:string;trajeto:number[][];linha?:string|null;cor_linha?:string|null;paradas?:{nome:string;lat:number;lon:number}[]};
type Props={posicao?:{lat:number;lon:number}|null;seguir?:boolean;url:string;trajeto?:number[][];trechos?:Trecho[];pontos?:Ponto[];height?:number;pickMode?:"origem"|"destino"|null;onMapPick?:(lat:number,lon:number)=>void};

export default function MapaPreview({pontos=[],height=365,trajeto=[],trechos=[],pickMode=null,onMapPick,posicao=null,seguir=false}:Props){
 const web=useRef<WebView>(null);
 const atualizar=()=>web.current?.injectJavaScript("window.citizenGPS && window.citizenGPS("+JSON.stringify(posicao)+","+JSON.stringify(seguir)+");true;");
 useEffect(()=>{atualizar();},[posicao?.lat,posicao?.lon,seguir]);
 const marcas=pontos.filter(p=>Number.isFinite(p.lat)&&Number.isFinite(p.lon));
 const payload=JSON.stringify({marcas}).replace(/</g,"\\u003c");
 const modo=JSON.stringify(pickMode);
 const linhas=JSON.stringify(trechos.length?trechos:trajeto.length?[{modal:"WALK",trajeto}]:[]).replace(/</g,"\\u003c");
 const html=`<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css">
<style>
html,body,#map{margin:0;width:100%;height:100%;background:#eff3f7;font-family:Inter,Arial,sans-serif}
.maplibregl-control-container .maplibregl-ctrl-top-right{top:48px;right:7px}
.maplibregl-ctrl-group{border-radius:12px!important;overflow:hidden;box-shadow:0 4px 16px rgba(51,97,145,.14)!important}
.maplibregl-ctrl-attrib{font-size:10px!important}
.pin{width:30px;height:30px;box-sizing:border-box;border:3px solid #fff;border-radius:50%;background:#0071e3;color:white;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:12px;box-shadow:0 3px 9px rgba(25,74,135,.27)}
.pin.end{background:#405fc7}
.legend{position:absolute;top:54px;left:15px;z-index:2;background:#fffffff2;border-radius:10px;padding:10px 12px;font-size:11px;font-weight:700;color:#244263;box-shadow:0 3px 12px #0001}.legend div{margin:4px 0}.legend b{display:inline-block;width:20px;height:4px;vertical-align:middle;margin-right:6px;border-radius:2px}
.tag{position:absolute;top:15px;left:15px;z-index:2;background:#fffffff0;color:#37516b;border-radius:12px;padding:10px 13px;font-weight:700;font-size:12px;box-shadow:0 4px 12px rgba(51,97,145,.12);pointer-events:none}
#error{display:none;position:absolute;left:12px;bottom:28px;right:12px;background:#fff4e9;color:#8f4e22;padding:11px;border-radius:10px;z-index:5;font-size:12px}
.maplibregl-popup-content{border-radius:12px;padding:12px;font-size:12px}
</style></head><body>
<div id="map" aria-label="Mapa interativo OpenFreeMap Positron"></div>
<div class="tag">OpenFreeMap · Positron</div><div id="legend" class="legend" style="display:none"></div><div id="error" role="alert"></div>
<script src="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js"></script>
<script>
(function(){
 const data=${payload};
 const pickMode=${modo};
 const trechos=${linhas};
 const errorBox=document.getElementById("error");
 function showError(message){errorBox.textContent=message;errorBox.style.display="block";}
 if(!window.maplibregl){showError("Biblioteca do mapa indisponível. Verifique sua conexão.");return;}
 try {
  const map=new maplibregl.Map({container:"map",style:"https://tiles.openfreemap.org/styles/positron",center:[-46.6333,-23.5505],zoom:12.5,attributionControl:true});
  let gpsMarker=null;
  window.citizenGPS=function(p,follow){
    if(!p){if(gpsMarker)gpsMarker.remove();gpsMarker=null;return;}
    if(!gpsMarker){const el=document.createElement("div");Object.assign(el.style,{width:"20px",height:"20px",border:"3px solid white",background:"#0071e3",borderRadius:"50%",boxShadow:"0 0 0 8px rgba(0,113,227,.22)"});gpsMarker=new maplibregl.Marker({element:el}).setLngLat([p.lon,p.lat]).addTo(map);}else gpsMarker.setLngLat([p.lon,p.lat]);
    if(follow)map.easeTo({center:[p.lon,p.lat],zoom:Math.max(map.getZoom(),16),duration:450});
  };
  map.addControl(new maplibregl.NavigationControl({showCompass:false}),"top-right");
  map.on("click",function(event){
    if(pickMode && window.ReactNativeWebView){
      window.ReactNativeWebView.postMessage(JSON.stringify({type:"map_pick",lat:event.lngLat.lat,lon:event.lngLat.lng}));
    }
  });
  map.on("error",function(event){if(!map.loaded())showError("Não foi possível carregar o mapa. Verifique o acesso ao OpenFreeMap.");});
  map.on("load",function(){
   errorBox.style.display="none";
   const bounds=new maplibregl.LngLatBounds();
   data.marcas.forEach(function(p){
    if(!Number.isFinite(p.lat)||!Number.isFinite(p.lon))return;
    const isEnd=p.tipo==="destino";
    const pin=document.createElement("div");
    pin.className="pin"+(isEnd?" end":"");
    pin.textContent=isEnd?"B":"A";
    const popup=new maplibregl.Popup({offset:18}).setText(String(p.nome|| (isEnd?"Destino":"Origem")));
    new maplibregl.Marker({element:pin,anchor:"center"}).setLngLat([p.lon,p.lat]).setPopup(popup).addTo(map);
    bounds.extend([p.lon,p.lat]);
   });
   const corTrecho=t=>t.modal==="WALK"?"#5F6D7E":t.modal==="BUS"?"#0071e3":(t.cor_linha&&/^#[0-9a-f]{6}$/i.test(t.cor_linha)?t.cor_linha:"#7155c8");
   const geometria=trechos.filter(t=>Array.isArray(t.trajeto)&&t.trajeto.length>=2&&t.trajeto.every(p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite)&&Math.abs(p[0])<=90&&Math.abs(p[1])<=180)).map(t=>({type:"Feature",properties:{cor:corTrecho(t),ape:t.modal==="WALK",rotulo:t.modal==="WALK"?"A pé":t.modal==="BUS"?"Ônibus"+(t.linha?" · "+t.linha:""):"Metrô / trem"+(t.linha?" · "+t.linha:"")},geometry:{type:"LineString",coordinates:t.trajeto.filter(p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite)).map(p=>[p[1],p[0]])}})).filter(t=>t.geometry.coordinates.length>=2);
   if(geometria.length){
     map.addSource("citizen-route",{type:"geojson",data:{type:"FeatureCollection",features:geometria}});
     map.addLayer({id:"citizen-route-outline",type:"line",source:"citizen-route",paint:{"line-color":"#fff","line-width":9},layout:{"line-join":"round","line-cap":"round"}});
     map.addLayer({id:"citizen-route-lines",type:"line",source:"citizen-route",paint:{"line-color":["get","cor"],"line-width":5},layout:{"line-join":"round","line-cap":"round"}});
     map.addLayer({id:"citizen-route-walk",type:"line",source:"citizen-route",filter:["==",["get","ape"],true],paint:{"line-color":"#5F6D7E","line-width":5,"line-dasharray":[1.2,1.2]},layout:{"line-join":"round","line-cap":"round"}});
     map.addLayer({id:"citizen-route-labels",type:"symbol",source:"citizen-route",layout:{"symbol-placement":"line","text-field":["get","rotulo"],"text-size":12,"text-font":["Noto Sans Regular"],"symbol-spacing":190,"text-rotation-alignment":"map","text-keep-upright":true,"text-optional":true},paint:{"text-color":"#183e67","text-halo-color":"#fff","text-halo-width":2.5}});
     const legend=document.getElementById("legend");
     const tipos=[];
     geometria.forEach(function(f){const nome=f.properties.ape?"A pé":f.properties.rotulo.startsWith("Ônibus")?"Ônibus":(f.properties.rotulo.startsWith("Metrô / trem · ")?f.properties.rotulo.slice("Metrô / trem · ".length):f.properties.rotulo);const cor=f.properties.cor;if(!tipos.some(t=>t.nome===nome&&t.cor===cor))tipos.push({nome,cor});});
     tipos.forEach(function(tipo){
       const item=document.createElement("div"),line=document.createElement("b");
       line.style.background=tipo.cor;
       item.appendChild(line);item.appendChild(document.createTextNode(tipo.nome));legend.appendChild(item);
     });
     if(tipos.length)legend.style.display="block";
     const paradas=trechos.flatMap(t=>(t.paradas||[]).map(p=>({type:"Feature",properties:{nome:p.nome,cor:corTrecho(t)},geometry:{type:"Point",coordinates:[p.lon,p.lat]}}))).filter(p=>p.geometry.coordinates.every(Number.isFinite));
     if(paradas.length){
       map.addSource("citizen-stations",{type:"geojson",data:{type:"FeatureCollection",features:paradas}});
       map.addLayer({id:"citizen-stations-markers",type:"circle",source:"citizen-stations",paint:{"circle-radius":5,"circle-color":["get","cor"],"circle-stroke-color":"#fff","circle-stroke-width":2}});
       map.addLayer({id:"citizen-stations-names",type:"symbol",source:"citizen-stations",layout:{"text-field":["get","nome"],"text-size":11,"text-font":["Noto Sans Regular"],"text-offset":[0,1.1],"text-anchor":"top","text-optional":true},paint:{"text-color":"#244263","text-halo-color":"#fff","text-halo-width":1.5}});
     }
     geometria.forEach(g=>g.geometry.coordinates.forEach(pos=>bounds.extend(pos)));
   }
   if(geometria.length&&!bounds.isEmpty())map.fitBounds(bounds,{padding:65,maxZoom:16,duration:0});
   else if(data.marcas.length===1&& !bounds.isEmpty())map.jumpTo({center:bounds.getCenter(),zoom:15});
   else if(data.marcas.length>1&& !bounds.isEmpty())map.fitBounds(bounds,{padding:65,maxZoom:16,duration:0});
   map.resize();
   if(window.ReactNativeWebView)window.ReactNativeWebView.postMessage(JSON.stringify({type:"map_ready"}));
  });
 }catch(e){showError("Falha ao iniciar o mapa Positron.");}
})();
</script></body></html>`;
 const source=useMemo(()=>({html,baseUrl:"https://tiles.openfreemap.org/"}),[html]);
 return <View style={{height,width:"100%",borderRadius:18,overflow:"hidden",backgroundColor:"#eff3f7"}}>
   <WebView ref={web} originWhitelist={["*"]} source={source} style={{flex:1}} javaScriptEnabled domStorageEnabled onMessage={(event)=>{
     try{
       const msg=JSON.parse(event.nativeEvent.data);
       if(msg.type==="map_ready")atualizar();
       if(msg.type==="map_pick"&&Number.isFinite(msg.lat)&&Number.isFinite(msg.lon))onMapPick?.(msg.lat,msg.lon);
     }catch{/* mensagem não reconhecida */}
   }}/>
 </View>;
}
