import { expect, test } from '@playwright/test';

test('mostra procedência CNES antes e depois da seleção e usa o ponto escolhido', async ({ page }) => {
  const aviso = 'Localização cadastrada no CNES; pode estar desatualizada. Acesso sem degraus não verificado.';
  const nome = 'HOSPITAL EXEMPLO, RUA TESTE, 780, São Paulo';
  await page.route('**/*', async route => {
    const url = new URL(route.request().url());
    if (url.pathname === '/enderecos/sugestoes') {
      const origem = url.searchParams.get('q')?.includes('Hospital');
      await route.fulfill({ json: { resultados: [{ nome: origem ? nome : 'Destino simulado',
        lat: origem ? -23.5952 : -23.55, lon: origem ? -46.6444 : -46.65,
        numero: '780', fonte: 'CNES / Ministério da Saúde',
        aviso_localizacao: origem ? aviso : undefined,
        coordenada_porta_confirmada: false }] } });
    } else if (url.pathname === '/rotas/reais') {
      await route.fulfill({ status: 409, json: { detail: 'Resposta simulada para verificar o pedido.' } });
    } else if (url.port === '8082') await route.continue();
    else await route.abort();
  });
  await page.goto('/');
  await page.getByRole('textbox', { name: 'ORIGEM', exact: true }).fill('Hospital Exemplo');
  await expect(page.getByText(aviso, { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Selecionar '+nome, exact: true }).click();
  await expect(page.getByText(aviso, { exact: true })).toBeVisible();
  await page.getByRole('textbox', { name: 'DESTINO', exact: true }).fill('Destino');
  await page.getByRole('button', { name: 'Selecionar Destino simulado', exact: true }).click();
  const pedido = page.waitForRequest(r => new URL(r.url()).pathname === '/rotas/reais');
  await page.getByRole('button', { name: 'Encontrar trajeto', exact: false }).click();
  expect((await pedido).postDataJSON().origem).toEqual({lat:-23.5952,lon:-46.6444});
});

test('mostra mais endereços e reinicia a lista quando a busca muda', async ({ page }) => {
  await page.route('**/*', async route => {
    const url = new URL(route.request().url());
    if (url.pathname === '/enderecos/sugestoes') {
      await route.fulfill({ json: { resultados: Array.from({length:12}, (_, i) => ({
        nome: i === 0 ? 'Shopping Cidade São Paulo, Avenida Paulista, 1230' : 'Lugar simulado '+i,
        lat:-23.56-i/10000, lon:-46.65, fonte:'OpenStreetMap/Photon'
      })) } });
    } else if (url.port === '8082') await route.continue();
    else await route.abort();
  });
  await page.goto('/');
  const campo = page.getByRole('textbox', {name:'ORIGEM', exact:true});
  await campo.fill('Cidade São Paulo');
  await expect(page.getByRole('button', {name:'Selecionar Shopping Cidade São Paulo, Avenida Paulista, 1230',exact:true})).toBeVisible();
  await expect(page.getByRole('button', {name:'Selecionar Lugar simulado 9',exact:true})).toHaveCount(0);
  await page.getByRole('button', {name:'Mostrar mais endereços de ORIGEM',exact:true}).click();
  await expect(page.getByRole('button', {name:'Selecionar Lugar simulado 9',exact:true})).toBeVisible();
  await campo.fill('Outra busca');
  await expect(page.getByRole('button', {name:'Mostrar mais endereços de ORIGEM',exact:true})).toBeVisible();
  await expect(page.getByRole('button', {name:'Selecionar Lugar simulado 9',exact:true})).toHaveCount(0);
});

test('avisa quando só o catálogo local está disponível', async ({ page }) => {
  const aviso = 'Busca geral temporariamente indisponível. A lista pode estar incompleta.';
  await page.route('**/*', async route => {
    const url = new URL(route.request().url());
    if (url.pathname === '/enderecos/sugestoes') {
      await route.fulfill({json:{aviso,resultados:[{nome:'Clínica simulada',lat:-23.55,lon:-46.65,fonte:'CNES'}]}});
    } else if (url.port === '8082') await route.continue();
    else await route.abort();
  });
  await page.goto('/');
  await page.getByRole('textbox', {name:'ORIGEM',exact:true}).fill('Clínica');
  await expect(page.getByText(aviso,{exact:true})).toBeVisible();
  await expect(page.getByRole('button', {name:'Selecionar Clínica simulada',exact:true})).toBeVisible();
});
