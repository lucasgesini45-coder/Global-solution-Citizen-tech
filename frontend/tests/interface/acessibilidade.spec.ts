import { expect, test, Page } from '@playwright/test';

// Somente contratos simulados. Não consultar provedores reais em testes de UI.
const aviso = 'Não foi possível confirmar um percurso sem degraus. Nenhuma rota foi recomendada para essa necessidade.';
const rota = {
  tipo: 'rota_real', fonte: 'Provedor simulado', tempo_min: 15,
  distancia_m: 1000, tarifa_centavos: 0, modal: 'ape',
  seguranca: { status: 'nao_verificada' }, aviso: 'Cenário simulado',
  acessibilidade: { status: 'NAO_VERIFICADA', aviso: 'Sem comprovação de acesso.' },
  trajeto: [[-23.55, -46.63], [-23.56, -46.64]],
  trechos: [{ modal: 'WALK', de: 'Origem teste', para: 'Destino teste', tempo_min: 15,
    trajeto: [[-23.55, -46.63], [-23.56, -46.64]] }],
};

async function preparar(page: Page) {
  // Substitui apenas o renderizador externo, preservando MapaPreview e seus efeitos.
  await page.addInitScript(() => {
    const fontes: Record<string, { data: any; setData: (d: any) => void }> = {};
    class MapFake {
      on(evento: string, fn: () => void) { if (evento === 'load') setTimeout(fn, 0); }
      off() {} addControl() {} resize() {} remove() {} fitBounds() {} jumpTo() {}
      loaded() { return true; } isStyleLoaded() { return true; }
      getLayer() { return true; } addLayer() {}
      getSource(id: string) { return fontes[id]; }
      addSource(id: string, source: { data: any }) {
        fontes[id] = { data: source.data, setData(d: any) { this.data = d; } };
      }
    }
    class MarkerFake { setLngLat() { return this; } setPopup() { return this; } addTo() { return this; } remove() {} }
    class PopupFake { setText() { return this; } }
    class BoundsFake { extend() { return this; } isEmpty() { return false; } getCenter() { return [0, 0]; } }
    (window as any).__fontesMapa = fontes;
    (window as any).maplibregl = {
      Map: MapFake, Marker: MarkerFake, Popup: PopupFake,
      NavigationControl: class {}, LngLatBounds: BoundsFake,
    };
  });
  await page.route('**/*', async route => {
    const url = new URL(route.request().url());
    if (url.pathname === '/enderecos/sugestoes') {
      const origem = url.searchParams.get('q')?.includes('Origem');
      await route.fulfill({ json: { resultados: [{ nome: origem ? 'Origem teste' : 'Destino teste',
        lat: origem ? -23.55 : -23.56, lon: origem ? -46.63 : -46.64, fonte: 'Simulada' }] } });
    } else if (url.port === '8082') await route.continue();
    else await route.abort();
  });
  await page.goto('/');
  await expect(page.getByText(/O itinerário foi calculado, mas o provedor/)).toHaveCount(0);
  await page.getByRole('textbox', { name: 'ORIGEM', exact: true }).fill('Origem');
  await page.getByRole('button', { name: 'Selecionar Origem teste', exact: true }).click();
  await page.getByRole('textbox', { name: 'DESTINO', exact: true }).fill('Destino');
  await page.getByRole('button', { name: 'Selecionar Destino teste', exact: true }).click();
}

const opcao = (page: Page) => page.getByRole('checkbox', { name: /Preciso de percurso sem escadas/ });
const buscar = (page: Page) => page.getByRole('button', { name: /Encontrar trajeto/ });
const pontosMapa = (page: Page) => page.evaluate(() =>
  Object.values((window as any).__fontesMapa).flatMap((s: any) => s.data.features)
    .filter((f: any) => f.geometry.type === 'LineString').length);

test('limpa o trajeto e mostra bloqueio sem retirar a necessidade', async ({ page }) => {
  await preparar(page);
  await page.route('**/rotas/reais', async route => {
    const exigencia = route.request().postDataJSON().evitar_escadas;
    await route.fulfill(exigencia ? { status: 409, json: { detail: aviso } } : { json: rota });
  });
  await buscar(page).click();
  await expect(page.getByText('1 itinerário', { exact: true })).toBeVisible();
  await expect.poll(() => pontosMapa(page)).toBe(1);
  await expect(page.getByText(/Acessibilidade não verificada:/)).toBeVisible();
  await opcao(page).click();
  await expect(page.getByText('1 itinerário', { exact: true })).toHaveCount(0);
  await expect.poll(() => pontosMapa(page)).toBe(0);
  await expect(page.getByText(/O itinerário foi calculado, mas o provedor/)).toHaveCount(0);
  await buscar(page).click();
  await expect(page.getByRole('alert')).toHaveText(aviso);
  await expect(opcao(page)).toBeChecked();
  await expect(page.getByText('1 itinerário', { exact: true })).toHaveCount(0);
  await page.screenshot({ path: `test-results/bloqueio-${test.info().project.name}.png`, fullPage: true });
});

for (const voltar of [false, true]) {
  test(`descarta resposta atrasada após mudar preferência (voltar=${voltar})`, async ({ page }) => {
    await preparar(page);
    let liberar!: () => void;
    const espera = new Promise<void>(resolve => { liberar = resolve; });
    await page.route('**/rotas/reais', async route => { await espera; await route.fulfill({ json: rota }); });
    const solicitacao = page.waitForRequest('**/rotas/reais');
    await buscar(page).click(); await solicitacao;
    await opcao(page).click();
    if (voltar) await opcao(page).click();
    const resposta = page.waitForResponse('**/rotas/reais');
    liberar(); await resposta;
    await expect(buscar(page)).toBeVisible();
    await expect(page.getByText('1 itinerário', { exact: true })).toHaveCount(0);
    await expect.poll(() => pontosMapa(page)).toBe(0);
  await expect(page.getByText(/O itinerário foi calculado, mas o provedor/)).toHaveCount(0);
  });
}

test('chat preserva a necessidade e não apresenta uma rota', async ({ page }) => {
  await preparar(page);
  await opcao(page).click();
  await page.route('**/agente/conversar', async route => {
    expect(route.request().postDataJSON().evitar_escadas).toBe(true);
    await route.fulfill({ json: { resposta: aviso, origem_resposta: 'acessibilidade_nao_confirmada',
      fontes: [], sugestoes: [], aviso: 'A necessidade de percurso sem degraus foi mantida.', rota: null } });
  });
  await page.getByRole('textbox', { name: 'Pergunta para o agente de IA' }).fill('Como chegar ao destino?');
  await page.getByLabel('Enviar pergunta', { exact: true }).click();
  await expect(page.getByText(aviso, { exact: true })).toBeVisible();
  await expect(opcao(page)).toBeChecked();
  await expect(page.getByText('1 itinerário', { exact: true })).toHaveCount(0);
});

test('preferências expõem seu estado e respondem ao teclado', async ({ page }) => {
  await preparar(page);
  for (const checkbox of [
    opcao(page),
    page.getByRole('checkbox', { name: 'Priorizar menos caminhada', exact: true }),
  ]) {
    await expect(checkbox).not.toBeChecked();
    await checkbox.focus();
    await expect(checkbox).toBeFocused();
    await page.keyboard.press('Space');
    await expect(checkbox).toBeChecked();
    await page.keyboard.press('Space');
    await expect(checkbox).not.toBeChecked();
  }
});

test('descarta rota atrasada do chat após mudar necessidade', async ({ page }) => {
  await preparar(page);
  let liberar!: () => void;
  const espera = new Promise<void>(resolve => { liberar = resolve; });
  await page.route('**/agente/conversar', async route => {
    await espera;
    await route.fulfill({ json: { resposta: 'Rota antiga', fontes: [], sugestoes: [], rota } });
  });
  await page.getByRole('textbox', { name: 'Pergunta para o agente de IA' }).fill('Como chegar?');
  const solicitacao = page.waitForRequest('**/agente/conversar');
  await page.getByRole('button', { name: 'Enviar pergunta', exact: true }).click();
  await solicitacao;
  await opcao(page).click();
  liberar();
  await expect(page.getByText('As preferências mudaram durante a consulta. Faça uma nova busca com as opções atuais.')).toBeVisible();
  await expect(page.getByText('Rota antiga', { exact: true })).toHaveCount(0);
  await expect(page.getByText('1 itinerário', { exact: true })).toHaveCount(0);
  await expect.poll(() => pontosMapa(page)).toBe(0);
});

test('Tab destaca controles e teclado atualiza seleção e expansão', async ({ page }) => {
  await preparar(page);
  await page.getByRole('textbox', { name: 'ORIGEM', exact: true }).focus();
  await page.keyboard.press('Tab');
  await expect(page.getByRole('textbox',{name:'Número do imóvel de ORIGEM',exact:true})).toBeFocused();
  await page.keyboard.press('Tab');
  const localizar = page.getByRole('button', { name: 'Usar minha localização', exact: true });
  await expect(localizar).toBeFocused();
  await expect(localizar).toHaveCSS('outline-style', 'solid');
  await expect(localizar).toHaveCSS('outline-width', '3px');
  await page.keyboard.press('Tab');
  const inverter = page.getByRole('button', { name: 'Inverter origem e destino', exact: true });
  await expect(inverter).toBeFocused();
  await page.keyboard.press('Space');
  await expect(page.getByRole('textbox', { name: 'ORIGEM', exact: true })).toHaveValue('Destino teste');
  await expect(page.getByRole('textbox', { name: 'DESTINO', exact: true })).toHaveValue('Origem teste');
  const todos = page.getByRole('button', { name: 'Todos os transportes', exact: true });
  const onibus = page.getByRole('button', { name: 'Ônibus', exact: true });
  await expect(todos).toHaveAttribute('aria-pressed', 'true');
  await onibus.focus();
  await page.keyboard.press('Enter');
  await expect(onibus).toHaveAttribute('aria-pressed', 'true');
  await expect(todos).toHaveAttribute('aria-pressed', 'false');
  const laboratorio = page.getByRole('button', { name: 'Laboratório acadêmico de rotas e tarifas', exact: true });
  await expect(laboratorio).toHaveAttribute('aria-expanded', 'false');
  await laboratorio.focus();
  await page.keyboard.press('Space');
  await expect(laboratorio).toHaveAttribute('aria-expanded', 'true');
  await expect(page.getByRole('button', { name: 'Executar simulação', exact: true })).toBeVisible();
  await page.keyboard.press('Space');
  await expect(laboratorio).toHaveAttribute('aria-expanded', 'false');
});

test('sugestão do chat funciona como botão pelo teclado', async ({ page }) => {
  await preparar(page);
  await page.route('**/agente/conversar', async route => {
    expect(route.request().postDataJSON().pergunta).toBe('Quais são meus direitos?');
    await route.fulfill({ json: { resposta: 'Resposta simulada para o teste de teclado.',
      fontes: [], sugestoes: [], rota: null } });
  });
  const sugestao = page.getByRole('button', { name: 'Quais são meus direitos?', exact: true });
  await sugestao.focus();
  await expect(sugestao).toHaveCSS('outline-style', 'solid');
  await page.keyboard.press('Space');
  await expect(page.getByText('Resposta simulada para o teste de teclado.', { exact: true })).toBeVisible();
});

test('seleciona alternativas com tempo custo e mapa próprios', async ({ page }) => {
  await preparar(page);
  const alternativas = [rota, {...rota, tempo_min:22, tarifa_centavos:530,
    trechos:[{...rota.trechos[0], tempo_min:22, trajeto:[[-23.55,-46.63],[-23.58,-46.65]]}],
    trajeto:[[-23.55,-46.63],[-23.58,-46.65]]}, {...rota, tempo_min:30, tarifa_centavos:null}];
  await page.route('**/rotas/reais', r=>r.fulfill({json:{...rota,alternativas}}));
  await buscar(page).click();
  await expect(page.getByText('3 itinerários',{exact:true})).toBeVisible();
  await page.getByRole('button',{name:'Selecionar rota 2',exact:true}).click();
  await expect(page.getByRole('button',{name:'Selecionar rota 2',exact:true})).toHaveAttribute('aria-pressed','true');
  await expect(page.getByText('R$ 5,30',{exact:true})).toBeVisible();
  await expect.poll(()=>page.evaluate(()=>JSON.stringify((window as any).__fontesMapa))).toContain('-46.65');
  await page.getByRole('button',{name:'Selecionar rota 3',exact:true}).click();
  await expect(page.getByText('Custo indisponível',{exact:true})).toBeVisible();
  await expect(page.getByText(/Custo desconhecido não significa gratuidade/)).toBeVisible();
});

test('permite número separado sem confirmar uma coordenada ausente', async ({page})=>{
  await preparar(page);
  let numero='';
  await page.route('**/enderecos/sugestoes?**', async r=>{
    numero=new URL(r.request().url()).searchParams.get('numero')||'';
    await r.fulfill({json:{resultados:[{nome:'Rua Mairinque',lat:-23.55,lon:-46.63,fonte:'Simulada',numero_solicitado:numero,numero_confirmado:false,aviso_numero:'Número não confirmado pela fonte. Confira o ponto no mapa antes de calcular.'}]}});
  });
  await page.getByRole('textbox',{name:'ORIGEM',exact:true}).fill('Rua Mairinque');
  await page.getByRole('textbox',{name:'Número do imóvel de ORIGEM',exact:true}).fill('125');
  await page.getByRole('button',{name:'Selecionar Rua Mairinque',exact:true}).click();
  expect(numero).toBe('125');
  await expect(page.getByRole('textbox',{name:'Número do imóvel de ORIGEM',exact:true})).toHaveValue('125');
  await expect(page.getByRole('alert')).toContainText('Número solicitado: 125. Número não confirmado');
});

test('exporta apenas a alternativa selecionada com geometria e avisos', async ({page})=>{
  await preparar(page);
  const alternativa = {...rota, tempo_min:27, tarifa_centavos:null,
    trajeto:[[-23.55,-46.63],[-23.57,-46.66]],
    trechos:[{...rota.trechos[0],tempo_min:27,
      trajeto:[[-23.55,-46.63],[-23.57,-46.66]],
      parada_de:'ID_RECEBIDO_DA_FONTE'}]};
  await page.route('**/rotas/reais', r=>r.fulfill({json:{...rota,alternativas:[rota,alternativa]}}));
  const botao=page.getByRole('button',{name:'Exportar trajeto para avaliação',exact:true});
  await expect(botao).toHaveCount(0);
  await buscar(page).click();
  await page.getByRole('button',{name:'Selecionar rota 2',exact:true}).click();
  const download=page.waitForEvent('download');
  await botao.click();
  const arquivo=await download;
  expect(arquivo.suggestedFilename()).toMatch(/^rotaviva_trajeto_rota2_.*\.json$/);
  const stream=await arquivo.createReadStream();
  const partes:Buffer[]=[];
  for await (const parte of stream!)partes.push(parte);
  const documento=JSON.parse(Buffer.concat(partes).toString('utf8'));
  expect(documento.tipo_documento).toBe('TRAJETO_PARA_AVALIACAO');
  expect(documento.alternativa_selecionada).toBe(2);
  expect(documento.uso_operacional_autorizado).toBe(false);
  expect(documento.ordem_coordenadas).toEqual(['latitude','longitude']);
  expect(documento.rota).toEqual(alternativa);
  expect(documento.contexto_selecao.origem.nome).toBe('Origem teste');
  expect(documento.contexto_selecao.destino.nome).toBe('Destino teste');
  expect(documento.contexto_selecao.origem.numero_confirmado).toBe(false);
  expect(documento.rota.alternativas).toBeUndefined();
  expect(documento.resposta_recebida_em).toBeTruthy();
  expect(documento).not.toHaveProperty('chat');
  await expect(page.getByText(/Download solicitado/)).toBeVisible();
  await opcao(page).click();
  await expect(botao).toHaveCount(0);
  await expect(page.getByText(/Download solicitado/)).toHaveCount(0);
});

test('exporta rota única sem inventar identificadores',async({page})=>{
  await preparar(page);
  await page.route('**/rotas/reais',r=>r.fulfill({json:rota}));
  await buscar(page).click();
  const download=page.waitForEvent('download');
  await page.getByRole('button',{name:'Exportar trajeto para avaliação',exact:true}).click();
  const stream=await (await download).createReadStream();
  const partes:Buffer[]=[];
  for await(const parte of stream!)partes.push(parte);
  const documento=JSON.parse(Buffer.concat(partes).toString('utf8'));
  expect(documento.alternativa_selecionada).toBe(1);
  expect(documento.rota).toEqual(rota);
  expect(documento.rota.trechos[0]).not.toHaveProperty('id_trecho');
});

test('acesso documentado exige escolher ponto e preserva aviso',async({page})=>{
  await preparar(page);
  await page.route('**/enderecos/sugestoes?**',async r=>{
    const q=new URL(r.request().url()).searchParams.get('q')||'';
    if(q.includes('701')) await r.fulfill({json:{resultados:[{nome:'Outro endereço',lat:-23.6,lon:-46.71,logradouro:'Outra rua',cidade:'São Paulo',numero_confirmado:true},{nome:'Av. Albert Einstein, 701',logradouro:'Av. Albert Einstein',cidade:'São Paulo',numero_confirmado:true,lat:-23.6,lon:-46.71,fonte:'Simulada'}],acessos:[]}});
    else await r.fulfill({json:{resultados:[],acessos:[{id:'D',nome:'Maternidade — Bloco D',endereco:'Avenida Albert Einstein, 701, São Paulo',detalhe:'Acesso documentado',fonte:'Simulada',aviso:'Ponto exato da porta não confirmado.'}]}});
  });
  await page.getByRole('textbox',{name:'ORIGEM',exact:true}).fill('maternidade éster safra');
  await page.getByRole('button',{name:'Buscar endereço do acesso Maternidade — Bloco D',exact:true}).click();
  await expect(page.getByRole('textbox',{name:'ORIGEM',exact:true})).toHaveValue('Avenida Albert Einstein, 701, São Paulo');
  const correto=page.getByRole('button',{name:'Selecionar Av. Albert Einstein, 701',exact:true});
  await expect(correto).toBeVisible();
  await expect(page.getByRole('button',{name:'Selecionar Outro endereço'})).toHaveCount(0);
  await correto.click();
  await expect(page.getByText(/Ponto exato da porta não confirmado/)).toBeVisible();
});

test('caminhada com pontos iguais exibe etapa a conferir',async({page})=>{
  await preparar(page);
  const transferencia={...rota,trechos:[{...rota.trechos[0],trajeto:[[-23.55,-46.63],[-23.55,-46.63]],tempo_min:2}]};
  await page.route('**/rotas/reais',r=>r.fulfill({json:transferencia}));
  await buscar(page).click();
  await expect(page.getByText('Etapa a conferir',{exact:true})).toBeVisible();
  await expect(page.getByText(/isto não confirma passagem sem degraus/)).toBeVisible();
  await expect(page.getByText('Caminhe de Origem teste até Destino teste',{exact:true})).toHaveCount(0);
});

test('seleciona entrada específica do local e envia o ponto escolhido',async({page})=>{
  await preparar(page);
  await page.route('**/enderecos/sugestoes?**',r=>r.fulfill({json:{resultados:[
    {nome:'Shopping Exemplo',ref_entradas:'W123',lat:-23.56,lon:-46.64,fonte:'Simulada'}
  ]}}));
  await page.route('**/enderecos/entradas?ref=W123',r=>r.fulfill({json:{entradas:[
    {nome:'Entrada A',lat:-23.561,lon:-46.641},{nome:'Entrada B',lat:-23.562,lon:-46.642}
  ]}}));
  await page.getByRole('textbox',{name:'DESTINO',exact:true}).fill('Shopping');
  await page.getByRole('button',{name:'Ver entradas de Shopping Exemplo'}).click();
  await page.getByRole('button',{name:'Escolher Entrada B de Shopping Exemplo'}).click();
  await expect(page.getByText(/Entrada escolhida no OpenStreetMap/)).toBeVisible();
  await page.route('**/rotas/reais',r=>r.fulfill({json:rota}));
  const pedido=page.waitForRequest(r=>r.url().endsWith('/rotas/reais')&&r.method()==='POST');
  await buscar(page).click();
  expect((await pedido).postDataJSON().destino).toEqual({lat:-23.562,lon:-46.642});
});

test('falha de entradas mantém a escolha do endereço geral',async({page})=>{
  await preparar(page);
  await page.route('**/enderecos/sugestoes?**',r=>r.fulfill({json:{resultados:[
    {nome:'Universidade Exemplo',ref_entradas:'R123',lat:-23.56,lon:-46.64,fonte:'Simulada'}
  ]}}));
  await page.route('**/enderecos/entradas?ref=R123',r=>r.fulfill({status:503,json:{}}));
  const campo=page.getByRole('textbox',{name:'ORIGEM',exact:true});
  await campo.fill('Universidade');
  await page.getByRole('button',{name:'Ver entradas de Universidade Exemplo'}).click();
  await expect(page.getByText(/Não foi possível consultar as entradas/)).toBeVisible();
  await page.getByRole('button',{name:'Selecionar Universidade Exemplo'}).click();
  await expect(campo).toHaveValue('Universidade Exemplo');
  await expect(page.getByText(/Não foi possível consultar as entradas/)).toHaveCount(0);
});

test('acessos do hospital continuam disponíveis com erro 503 e número agrupado',async({page})=>{
  await preparar(page);
  const acesso={id:'D',nome:'Maternidade Bloco D',endereco:'Avenida Albert Einstein, 701, Morumbi, São Paulo',detalhe:'3º andar',aviso:'Confira a porta.'};
  await page.route('**/enderecos/sugestoes?**',r=>{
    const numero=new URL(r.request().url()).searchParams.get('q')?.includes('701');
    const item=numero?{nome:'Avenida Albert Einstein, 627/701',logradouro:'Avenida Albert Einstein',cidade:'São Paulo',
      numero_confirmado:false,numero_compartilhado:true,numero_solicitado:'701',aviso_numero:'Ponto aproximado. Confira a entrada.'}:
      {nome:'Einstein Morumbi',ref_entradas:'W75490092',acessos_documentados:[acesso]};
    return r.fulfill({json:{resultados:[{...item,lat:-23.6,lon:-46.71}]}});
  });
  await page.route('**/enderecos/entradas?**',r=>r.fulfill({status:503,json:{}}));
  await page.getByRole('textbox',{name:'DESTINO',exact:true}).fill('Einstein');
  await page.getByRole('button',{name:'Ver entradas de Einstein Morumbi'}).click();
  await expect(page.getByText(/O serviço do mapa está indisponível/)).toBeVisible();
  await page.getByRole('button',{name:'Consultar endereço de Maternidade Bloco D'}).click();
  await page.getByRole('button',{name:'Usar ponto aproximado de Avenida Albert Einstein, 627/701'}).click();
  await expect(page.getByText(/Número solicitado: 701. Ponto aproximado/)).toBeVisible();
});

test('compara caminhada e traduz termos preservando a exportação',async({page})=>{
  await preparar(page);
  const primeira={...rota,modal:"todos",priorizou_menos_caminhada:true,caminhada_m:740,trechos:[
    {...rota.trechos[0],de:'START',para:'END'}
  ]};
  const segunda={...rota,caminhada_m:null};
  await page.route('**/rotas/reais',r=>r.fulfill({json:{
    ...primeira,alternativas:[primeira,segunda]
  }}));
  await buscar(page).click();
  await expect(page.getByText('A pé no trajeto: 740 m',{exact:true})).toBeVisible();
  await expect(page.getByText('Distância a pé não informada',{exact:true})).toBeVisible();
  await expect(page.getByText(/com maior prioridade para menos caminhada/)).toBeVisible();
  await expect(page.getByText('Caminhe de seu ponto de partida até seu destino',{exact:true})).toBeVisible();
  const arquivo=page.waitForEvent('download');
  await page.getByRole('button',{name:'Exportar trajeto para avaliação',exact:true}).click();
  const stream=await (await arquivo).createReadStream();
  const partes:Buffer[]=[];
  for await(const parte of stream!)partes.push(parte);
  const documento=JSON.parse(Buffer.concat(partes).toString('utf8'));
  expect(documento.rota.trechos[0].de).toBe('START');
  expect(documento.rota.trechos[0].modal).toBe('WALK');
});

test('mostra cenários de pagamento sem tratar a estimativa como tarifa confirmada',async({page})=>{
  await preparar(page);
  const estimativa={status:'estimativa',cenarios:[
    {pagamento:'Bilhete Único comum',centavos:530},{pagamento:'Dinheiro',centavos:1060}
  ],aviso:'Sem viagem anterior na integração.',fonte:'https://www.sptrans.com.br/tarifas',consultada_em:'2026-12-16'};
  await page.route('**/rotas/reais',r=>r.fulfill({json:{...rota,modal:'todos',tarifa_centavos:null,estimativa_tarifa:estimativa}}));
  await buscar(page).click();
  await expect(page.getByText('Bilhete Único comum: R$ 5,30',{exact:true})).toBeVisible();
  await expect(page.getByText('Dinheiro: R$ 10,60',{exact:true})).toBeVisible();
  await expect(page.getByText('Custo estimado por pagamento',{exact:true})).toBeVisible();
  const arquivo=page.waitForEvent('download');
  await page.getByRole('button',{name:'Exportar trajeto para avaliação',exact:true}).click();
  const stream=await (await arquivo).createReadStream();
  const partes:Buffer[]=[];
  for await(const parte of stream!)partes.push(parte);
  const documento=JSON.parse(Buffer.concat(partes).toString('utf8'));
  expect(documento.rota.tarifa_centavos).toBeNull();
  expect(documento.rota.estimativa_tarifa).toEqual(estimativa);
});

test('número editado aparece na origem e reconfirma o ponto agrupado antes de calcular',async({page})=>{
  await preparar(page);
  await page.route('**/enderecos/sugestoes?**',r=>{
    const numero=new URL(r.request().url()).searchParams.get('numero')||'';
    return r.fulfill({json:{resultados:[{nome:'Avenida Albert Einstein, 627/701, Morumbi, São Paulo',
      numero:'627/701',logradouro:'Avenida Albert Einstein',cidade:'São Paulo',lat:-23.6,lon:-46.715,
      numero_solicitado:numero||null,numero_confirmado:false,numero_compartilhado:numero==='701',
      aviso_numero:numero?'Ponto aproximado. Confira a entrada.':null}]}});
  });
  const origem=page.getByRole('textbox',{name:'ORIGEM',exact:true});
  await origem.fill('Einstein');
  await page.getByRole('button',{name:'Selecionar Avenida Albert Einstein, 627/701, Morumbi, São Paulo',exact:true}).click();
  await page.getByRole('textbox',{name:'Número do imóvel de ORIGEM',exact:true}).fill('701');
  await expect(origem).toHaveValue('Avenida Albert Einstein, 701, Morumbi, São Paulo');
  await expect(page.getByLabel('Endereço completo de ORIGEM',{exact:true})).toHaveText('Avenida Albert Einstein, 701, Morumbi, São Paulo');
  await expect(page.getByRole('alert')).toContainText('Número solicitado: 701');
  await page.route('**/rotas/reais',r=>r.fulfill({json:rota}));
  const pedido=page.waitForRequest(r=>r.url().endsWith('/rotas/reais')&&r.method()==='POST');
  await buscar(page).click();
  expect((await pedido).postDataJSON().origem).toEqual({lat:-23.6,lon:-46.715});
});

test('número de outra rua não reconfirma coordenadas antigas',async({page})=>{
  await preparar(page);
  await page.route('**/enderecos/sugestoes?**',r=>r.fulfill({json:{resultados:[{
    nome:'Rua Vizinha, 701',logradouro:'Rua Vizinha',cidade:'São Paulo',lat:-23.6,lon:-46.71,
    numero_solicitado:'701',numero_confirmado:true
  }]}}));
  await page.getByRole('textbox',{name:'Número do imóvel de ORIGEM',exact:true}).fill('701');
  await page.getByRole('button',{name:'Selecionar Rua Vizinha, 701',exact:true}).waitFor();
  await expect(page.getByLabel('Endereço completo de ORIGEM',{exact:true})).toHaveCount(0);
  let chamadas=0;
  await page.route('**/rotas/reais',r=>{chamadas++;return r.fulfill({json:rota});});
  await buscar(page).click();
  await expect(page.getByText('Selecione um endereço sugerido nos dois campos para calcular a rota.',{exact:true})).toBeVisible();
  expect(chamadas).toBe(0);
});

test('destaca vantagens por rota e preserva seleção',async({page})=>{
 await preparar(page);
 const alternativas=[{...rota,tempo_min:20,caminhada_m:800},{...rota,tempo_min:30,caminhada_m:300}].map((r,i)=>({...r,tarifa_centavos:null,estimativa_tarifa:{status:'estimativa',cenarios:[{pagamento:'Dinheiro',centavos:i?530:1060}],aviso:'Estimativa.',fonte:'SPTrans',consultada_em:'2026-12-17'}}));
 await page.route('**/rotas/reais',r=>r.fulfill({json:{...alternativas[0],alternativas}}));
 await buscar(page).click();
 const primeira=page.getByRole('button',{name:'Selecionar rota 1',exact:true});
 const segunda=page.getByRole('button',{name:'Selecionar rota 2',exact:true});
 await expect(primeira).toContainText('Mais rápida · tempo estimado');
 await expect(segunda).toContainText('Menos caminhada');
 await expect(segunda).toContainText('Menor custo estimado · Dinheiro');
 await segunda.click();
 await expect(segunda).toHaveAttribute('aria-pressed','true');
});

test('resumo legível descreve tempo caminhada custo e trocas ao teclado',async({page})=>{
 await preparar(page);
 const alternativa={...rota,tempo_min:25,caminhada_m:400,tarifa_centavos:530,trechos:[{...rota.trechos[0],modal:'BUS',linha:'L1'},{...rota.trechos[0],modal:'WALK'},{...rota.trechos[0],modal:'BUS',linha:'L2'}]};
 await page.route('**/rotas/reais',r=>r.fulfill({json:{...rota,alternativas:[rota,alternativa]}}));
 await buscar(page).click();
 const cartao=page.getByRole('button',{name:'Selecionar rota 2',exact:true});
 await expect(cartao).toHaveAccessibleDescription(/Tempo estimado: 25 min.*400 m.*1 troca de transporte prevista.*R\$ 5,30/);
 await cartao.focus();await page.keyboard.press('Enter');
 await expect(cartao).toHaveAttribute('aria-pressed','true');
 await expect(cartao).toContainText('Rota 2 · Selecionada');
 await expect(cartao.getByText('Tempo estimado: 25 min')).toHaveCSS('font-size','18px');
});

test('mapa reserva altura no celular sem sobrepor sugestões',async({page})=>{
 await page.setViewportSize({width:390,height:844});
 await preparar(page);
 await page.route('**/rotas/reais',r=>r.fulfill({json:{...rota,alternativas:[rota,{...rota,tempo_min:30}]}}));
 async function verificarLayout(){
  const mapa=await page.getByTestId('painel-mapa').boundingBox();
  const desenho=await page.getByLabel('Mapa OpenFreeMap Positron',{exact:true}).boundingBox();
  const rotas=await page.getByTestId('painel-rotas').boundingBox();
  expect(desenho!.height).toBeGreaterThanOrEqual(389);
  expect(mapa!.height).toBeGreaterThan(desenho!.height);
  expect(rotas!.y).toBeGreaterThanOrEqual(mapa!.y+mapa!.height);
  expect(desenho!.y+desenho!.height).toBeLessThanOrEqual(mapa!.y+mapa!.height);
 }
 await verificarLayout();
 await buscar(page).click();
 await page.getByRole('button',{name:'Selecionar rota 2',exact:true}).click();
 await verificarLayout();
 await page.setViewportSize({width:844,height:390});
 await verificarLayout();
});
