const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const ts=require('typescript');
const vm=require('node:vm');
const path=require('node:path');
const source=fs.readFileSync(path.join(__dirname,'../../utils/exportarTrajeto.ts'),'utf8');
const code=ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.CommonJS}}).outputText;
const sandbox={exports:{},Date};vm.runInNewContext(code,sandbox);
const exportar=(...args)=>JSON.parse(JSON.stringify(sandbox.exports.prepararExportacao(...args)));
const ponto={nome:'Porta fictícia A, 100',lat:-23.5,lon:-46.6,fonte:'Teste',numero_solicitado:'100',
  acesso_documentado:{id:'A',nome:'Bloco fictício',endereco:'Rua fictícia, 100',detalhe:'Entrada lateral',fonte:'Fonte fictícia',aviso:'Porta não confirmada'},
  acessos_documentados:[{id:'NAO_ESCOLHIDO'}]};
test('preserva somente acesso escolhido e alternativa sem aprovar',()=>{
 const rota={tempo_min:10,alternativas:[{}]};
 const d=exportar(rota,2,'2026-12-23',{origem:ponto,destino:ponto});
 assert.equal(d.contexto_selecao.origem.nome,ponto.nome);
 assert.deepEqual(d.contexto_selecao.origem.acesso_documentado,ponto.acesso_documentado);
 assert.equal(d.contexto_selecao.origem.numero_confirmado,false);
 assert.equal(d.contexto_selecao.origem.acessos_documentados,undefined);
 assert.equal(d.rota.alternativas,undefined);assert.equal(d.uso_operacional_autorizado,false);
});
test('copia metadados sem compartilhar acesso mutável',()=>{
 const original=structuredClone(ponto);
 const d=sandbox.exports.prepararExportacao({},1,null,{origem:original,destino:null});
 original.nome='ALTERADO';original.acesso_documentado.nome='ALTERADO';
 assert.equal(d.contexto_selecao.origem.nome,ponto.nome);
 assert.equal(d.contexto_selecao.origem.acesso_documentado.nome,ponto.acesso_documentado.nome);
 assert.equal(d.contexto_selecao.destino,null);
});
test('ausencia de contexto nao inventa enderecos',()=>{
 assert.equal(exportar({},1,null).contexto_selecao,null);
});
