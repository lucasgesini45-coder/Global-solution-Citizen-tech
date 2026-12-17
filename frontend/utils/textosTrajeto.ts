// Traduções apenas na apresentação. A exportação preserva a resposta original.
export function nomeModal(modal:string):string {
  return ({
    WALK:"A pé", BUS:"Ônibus", SUBWAY:"Metrô", METRO:"Metrô",
    RAIL:"Trem", TRAIN:"Trem", TRAM:"Bonde", FERRY:"Barco",
    CABLE_CAR:"Teleférico", FUNICULAR:"Funicular", TROLLEYBUS:"Trólebus",
    TRANSIT:"Transporte público", AIRPLANE:"Avião", BIKE:"Bicicleta",
  } as Record<string,string>)[modal.toUpperCase()] || "Transporte";
}

export function nomeLocal(nome:string):string {
  const valor=nome.trim().toUpperCase();
  if(valor==="START")return "seu ponto de partida";
  if(valor==="END")return "seu destino";
  return nome;
}

export function textoCaminhada(metros:number|null|undefined):string {
  if(typeof metros!=="number"||!Number.isFinite(metros)||metros<0)return "Distância a pé não informada";
  return "A pé no trajeto: "+(metros>=1000?(metros/1000).toFixed(1).replace(".",",")+" km":Math.round(metros)+" m");
}
