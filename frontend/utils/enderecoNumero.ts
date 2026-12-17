export function comNumero(texto:string, numero:string):string {
  const limpo=texto.trim();
  const campo=/,\s*\d{1,6}[A-Za-z]?(?:\s*[/;-]\s*\d{1,6}[A-Za-z]?)*(?=\s*,|$)/;
  if(campo.test(limpo))return limpo.replace(campo,numero.trim()?", "+numero.trim():"");
  const partes=limpo.split(",");
  if(numero.trim())partes.splice(1,0," "+numero.trim());
  return partes.join(",");
}

export function textoNormalizado(texto:string):string {
  return texto.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim()
    .replace(/^av\.?\s+/,"avenida ").replace(/^r\.?\s+/,"rua ");
}
