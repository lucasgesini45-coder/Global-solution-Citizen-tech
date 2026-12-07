# Aceite final — Pessoa 2 | Citizen Tech
Data 07/12/2026. Escopo São Paulo capital e RMSP. Base comprovada: `409e512b858baa789c2220a968765ac206ab14fb`, PR #10 draft, aberto, mergeable informado pela API GitHub; não equivale a aprovação de revisão. Sem merge/deploy.

## Evidências verificadas
- [CI backend](https://github.com/lucasgesini45-coder/Global-solution-Citizen-tech/actions/runs/47840190092): 272 testes aprovados, 1 aviso, 1179/1304 linhas (90,41%); 8/8 módulos críticos >=85%, TypeScript aprovado.
- [E2E controlado](https://github.com/lucasgesini45-coder/Global-solution-Citizen-tech/actions/runs/47840190021): desktop/mobile aprovados.
- [E2E real](https://github.com/lucasgesini45-coder/Global-solution-Citizen-tech/actions/runs/47840189936): desktop H02 HTTP 200, 16 alternativas, 5 trechos, 1,896 s; mobile H06 HTTP 200, 13 alternativas, 3 trechos, 1,037 s. Base, geometria, marcadores, atualização, visibilidade e remoção validadas; zero exceções JS. Artefato 16069056193.
- [Homologação](https://github.com/lucasgesini45-coder/Global-solution-Citizen-tech/actions/runs/47840189920): artefato 16067668557, digest informado pelo GitHub sha256:6a08f112aed667d7c1ffdad9657b305124c53d3ae489922b2b0715fd8372f805. 12/12 respostas, 168 alternativas, 168 cronologias consistentes, 101 tarifas confirmadas pelo motor, 157 geometrias completas, 146 categorias compatíveis. P95 1,754s, 12 observações, sem geocodificação, não teste de carga.
- [Atualização](https://github.com/lucasgesini45-coder/Global-solution-Citizen-tech/actions/runs/47840189879): artefato 16069067894; SPTrans sem alterações; ARTESP de 03/12/2026, 824 linhas, 25.105 paradas, 86.821 viagens, 4.552.975 horários, 821 referências candidatas. Três feeds regionais não configurados; catálogo candidato não publicado.

## Matriz de aceite
| Requisito | Situação | Evidência / limite |
|---|---|---|
| RF01 | Parcial | SPTrans, ARTESP selecionada, perfis/cartões, fonte/vigência; demais linhas e seções não confirmadas |
| RF02 | Parcial | Integrações verificadas e referências condicionadas; transferências em área paga e combinações ARTESP pendentes |
| RF03 | Parcial | Etapas, cronologia, espera, caminhada e horários BRT; calendário/pontos exatos não comprovados independentemente |
| RF04 | Aprovado nos cenários testados | Ordenação, deduplicação, tarifa confirmada, seleção e mapa |
| RF05 | Parcial | Importador, diagnóstico, coleta; feeds autorizados regionais, Fares V2 e publicação pendentes |
| RNF01 | Meta atingida na amostra | P95 1,754s, sem carga/E2E amplo |
| RNF02 | Proteções implementadas | Desconhecidos sinalizados; não é certificação universal |
| RNF03 | Aprovado nos testes | Indisponibilidade tratada; terceiros best-effort |
| RNF04 | Implementado no módulo | Variáveis de ambiente; não auditoria de segurança integral |
| RNF05 | Implementado | Separação de provedores, tarifas, atualização, cobertura |
| RNF06 | Aprovado | 8/8 módulos >=85% na base |
| RNF07 | Parcial | Fontes e datas de regras; atualização/cobertura não integral |
| RNF08 | Aprovado nos testes | 272 testes e contratos preservados |
| RNF09 | Aprovado no web testado | 1440x900 e 390x844; nativo não validado |
| RNF10 | Correção em revalidação | Timeout e tratamento existentes; TTL 300s (vazio 60s), cache limitado 128, rejeição de resposta HTTP acima do limite |
| RNF11 | Parcial | Busca efêmera em memória, sem persistência no módulo; política de logs/privacidade em produção não auditada |

## 12 consultas reais — nova amostra
| Caso | Alternativas | Total confirmado | Geometria completa | Categoria compatível |
|---|---:|---:|---:|---:|
| H01 | 16 | 16 | 16 | 16 |
| H02 | 15 | 15 | 15 | 15 |
| H03 | 16 | 9 | 16 | 9 |
| H04 | 16 | 16 | 16 | 16 |
| H05 | 15 | 15 | 15 | 15 |
| H06 | 12 | 12 | 12 | 12 |
| H07 | 8 | 8 | 8 | 8 |
| H08 | 13 | 0 | 13 | 13 |
| H09 | 16 | 1 | 13 | 16 |
| H10 | 16 | 5 | 16 | 13 |
| H11 | 16 | 4 | 16 | 5 |
| H12 | 9 | 0 | 1 | 8 |
| Total | 168 | 101 | 157 | 146 |

Inspeção dos JSON: H08 alternativas 4, 10 e 12 (563 + 707A-10) R$ 10,70 de referência, total nulo; H09 alternativa 5 (056) R$ 7,20 confirmada pelo motor; H11 alternativas 1–5 R$ 9,38 condicionados (ônibus + L5 + L1), 6–12 R$ 5,40 condicionados (L5 + L1), 13–16 ônibus apenas R$ 5,30 não satisfazem categoria integração; H12 alternativas 2–9 L9/L4 R$ 5,40 condicionados, todas sem geometria completa. H12 alternativa 1 ônibus ARTESP não satisfaz integração. Não confundir total calculado com débito real.

0/12 homologações independentes integrais: pontos, horários exatos e caminhada não conferidos por fonte distinta; H03/H11 de 12/12/2026 ainda futuros. Relatório [homologacao-independente-pessoa2.md](homologacao-independente-pessoa2.md) mantém fontes e revisão histórica. Não fabricar evidência para aprovar.

## Decisão de entrega
A demonstração web é tecnicamente comprovada nos dois cenários reais. Aceite integral do PRD permanece condicionado à homologação independente e cobertura tarifária/GTFS definida. Não marcar 100%, não sair de draft sem decisão do responsável. Contratos propostos /api/fares/* e /api/routes/plan não implementados como endpoints separados: usa-se /rotas/reais, /health, /enderecos/sugestoes e dois endpoints de cobertura. Não é necessário reestruturar arquitetura nesta fase. Expansão estadual fora do escopo atual.

## Execução local
Na raiz: `python -m pip install -r backend/requirements.txt coverage`, `python -m uvicorn backend.src.api:app --host 127.0.0.1 --port 8000`.
Em outro terminal: `cd frontend && npm ci && npm run web`; API padrão http://127.0.0.1:8000; para alterar, configurar EXPO_PUBLIC_API_URL. Usar provedores autorizados em produção, ORS_API_KEY opcional para fallback a pé.
Testes: `python -m coverage run --source=backend.src -m pytest backend/tests -v`, `python -m coverage json`, `python backend/tests/verificar_cobertura.py` (conferir parâmetros conforme workflow), `cd frontend && npx tsc --noEmit`. E2E: workflows frontend-pessoa2.yml e frontend-mapa-real.yml. Atualização: `python -m backend.src.transporte.atualizacao` sem publicar candidatos automaticamente.
Correção de resiliência posterior à base: testes de validade, limite e falha de cache e limite/tipo de resposta HTTP; CI nova ainda necessária.

## Revisão posterior — bc91ea8
Todos os 5 workflows aprovados. 276 testes, 1 aviso, 2 subtestes, cobertura 1212/1334 (90,85%), 8/8 módulos acima de 85%. Correções de cache e limite de resposta aprovadas. Nova amostra 12/12, 167 alternativas, 167 cronologias, 99 tarifas confirmadas pelo motor, 156 geometrias completas, 144 categorias compatíveis, p95 1,449s. A revisão das fontes oficiais e alternativas selecionadas está em [homologacao-independente-pessoa2.md](homologacao-independente-pessoa2.md): 9/12 totais compatíveis, 3/12 referências condicionadas, 0/12 aprovação independente integral. Status de aceite permanece parcial. Nenhum merge/deploy.

## Aquisição e confronto GTFS
[Relatório](cruzamento-gtfs-pessoa2.md): aquisição 2/2, 17/17 linhas encontradas, 12/12 itinerários corroborados, 19/19 etapas com paradas e sentido correspondentes; H08 divergência temporal relevante, H09 compatibilidade aproximada. RF03/RF05 continuam parciais; não houve importação em produção nem aprovação independente integral.

## Revisão H08 — alternativa substituída na auditoria
[Revisão da H08](revisao-h08-pessoa2.md): alternativa 6 rejeitada para aceite cruzado. Alternativa 16 (563 + 675K-10) tem saída inicial coincidente, diferenças +11/+26 s e margem de 34 s após caminhada estimada. Horário municipal por frequência e tarifa condicionados; sem homologação integral. Os números anteriores permanecem como evidência histórica.

## Revisão H12
[Relatório](revisao-h12-pessoa2.md). Correção de identificação e apresentação de transferência interna com fonte e lacuna explícita; não comprova percurso físico nem distância interna. Nova CI pendente.

## Resultado visual — be639be, 07/12/2026
[CI 47875117533](https://github.com/lucasgesini45-coder/Global-solution-Citizen-tech/actions/runs/47875117533), artefato 16084222662 inspecionado. H12 alternativa 2 em desktop e mobile: HTTP 200, latências 1,410 e 1,484 s; quatro features reais, fingerprint ddb62aa6 em ambos, 6/7 feições renderizadas, dois marcadores, sem sobreposição, zero exceções JS e falhas de rede registradas. Viewports 1440x900 e 390x844, mapas 694x431 e 332x390. Capturas do mapa, aviso, tarifa e etapa inspecionadas: cores Esmeralda/Amarela coerentes, lacuna informada, referência R$5,40 condicionada, instrução e fonte exibidas. Mobile com intervalo de 14 px entre painéis. Aprovação visual web nos cenários testados; não comprova percurso interno ou dispositivo nativo. Sugestões de endereço controladas; rota e mapa reais. Todos os seis workflows aprovados; 286 testes, 1 aviso, 2 subtestes, cobertura 1236/1360=90,88%; homologação 12/12 respostas, p95 1,883 s, não aprovação independente integral. Nenhuma correção visual adicional necessária nesta rodada.

## Caminhadas
[Auditoria geométrica](auditoria-caminhadas-pessoa2.md): 30/31 etapas com distância e geometria, maior diferença por etapa 2,345 m. Consistência com geometria do próprio provedor, não validação cartográfica independente. H12 permanece sem distância interna.

## Cobertura regional
[Auditoria regional GTFS](auditoria-regional-gtfs-pessoa2.md): 485 linhas ARTESP no recorte por extremos, 463 tarifas candidatas não auditadas; importação isolada em CI pendente. Não representa cobertura integral nem publicação.

## Qualidade do GTFS regional — pré-validação
ARTESP: 485 linhas candidatas, 459 com horários, 26 sem serviço importável no arquivo (1.551 viagens sem stop_times). Pré-validação dos originais, correção do recorte e da leitura de metadados; importação SQLite real ainda não comprovada. Veja [auditoria regional](auditoria-regional-gtfs-pessoa2.md).
