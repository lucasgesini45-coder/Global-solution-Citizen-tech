# Auditoria final do PRD — Pessoa 2
Data: 07/12/2026. Base auditada: bafda990b40e9bc3bab25b76655a515d00704e7b. PR #10 em draft.

Evidências: [CI 47826267105](https://github.com/lucasgesini45-coder/Global-solution-Citizen-tech/actions/runs/47826267105): 245 testes aprovados, 1 warning, typecheck aprovado. [Coleta 47826267257](https://github.com/lucasgesini45-coder/Global-solution-Citizen-tech/actions/runs/47826267257): tabela SPTrans sem mudanças; ARTESP 03/12/2026: 824 linhas, 25105 paradas, 86821 viagens, 4552975 horários, 821 referências candidatas. Três feeds regionais não configurados. [Homologação 47826267094](https://github.com/lucasgesini45-coder/Global-solution-Citizen-tech/actions/runs/47826267094): 12/12 respostas, 164 alternativas, todas cronologicamente consistentes conforme o verificador existente, 99 tarifas confirmadas pelo motor, 150 geometrias completas, 140 alternativas da categoria esperada. Não equivale a validação independente.

| ID | Alternativas | Tarifas calculadas | Geometria completa | Categoria compatível |
|---|---:|---:|---:|---:|
| H01 | 16 | 16 | 16 | 16 |
| H02 | 15 | 15 | 15 | 15 |
| H03 | 16 | 9 | 16 | 9 |
| H04 | 15 | 15 | 15 | 15 |
| H05 | 16 | 16 | 16 | 16 |
| H06 | 12 | 12 | 12 | 12 |
| H07 | 7 | 7 | 7 | 7 |
| H08 | 10 | 0 | 10 | 10 |
| H09 | 16 | 0 | 12 | 16 |
| H10 | 14 | 5 | 14 | 9 |
| H11 | 16 | 4 | 16 | 5 |
| H12 | 11 | 0 | 1 | 10 |

## Aceite e pendências
- RF01 parcial: 22 linhas ARTESP, tabela SPTrans, TOP/BU, perfis, fontes, vigência; falta cobertura integral, revisão de candidatas, seções e demais benefícios. Sem evidência de débito real.
- RF02 parcial: 15 linhas integradas, regras municipais, referências condicionais TDI e área paga; ARTESP/ARTESP e condições especiais não comprovadas. Domingo com ônibus municipal gratuito e um embarque ferroviário com BU elegível corrigido conforme https://www.sptrans.com.br/perguntas-e-respostas/?sobre=tarifa-zero.
- RF03: correção de intervalos entre etapas, duração caminhada, partida/chegada, locais de baldeação, preservação das paradas intermediárias; calendário do provedor externo não validado independentemente.
- RF04: ordenação numérica integral, desconhecidos ao final, comparação econômica só confirmada. Typecheck da correção pendente.
- RF05 parcial: diagnóstico local e coleta oficial funcionais, correção da importação de frequências (preserva viagens regulares e intervalos múltiplos); fontes regionais autorizadas, municípios, Fares V2 e publicação automática de tarifas ainda pendentes.
- RNF01/RNF06: medição p95 por amostra real e cobertura por módulo incluídas no CI; meta 5s e 85% não comprovada. Não reduzir metas. RNF02/RNF07: casos de falta de evidência não aprovados. RNF03/04/05/08/10: tratamentos, estrutura e regressão existentes; não certificar todo o ambiente de produção. RNF09: execução visual e acessibilidade pendentes. RNF11: não persistir consultas pessoais nesta rotina; apenas pontos públicos de homologação.
- API: /rotas/reais, /health e endpoints de cobertura implementam parte do contrato; endpoints propostos de catálogo/cálculo não implementados, preservar contrato atual.
- Homologação: 12/12 consultas, 0/12 aprovação formal independente. H08/H09/H12 sem total confirmado; H12 geometria incompleta em 10/11. Conferência por operador e coordenadas pendente. Não alterar dados para forçar aprovação.
- PR #10 em draft; sem merge/deploy; agendamento só após merge, persistência Render não configurada.

## Execução
`python -m pip install -r backend/requirements.txt coverage`
`python -m coverage run --source=backend.src -m pytest backend/tests -v`
`python -m coverage report --show-missing`
`python -m backend.tests.homologacao.consultar_viagens`
`python -m backend.src.transporte.atualizacao`
Frontend: `cd frontend && npm ci && npx tsc --noEmit`.

## Medição de cobertura e desempenho — commit 506a6de
[CI 47828585439](https://github.com/lucasgesini45-coder/Global-solution-Citizen-tech/actions/runs/47828585439): 248 testes aprovados, 1 aviso; TypeScript aprovado. Cobertura de linhas dos 8 módulos: 1032/1237 (83,43%). API 90%, integrações ARTESP 89%, tarifas ARTESP 88%, tarifas reais 90%, Transitous 89%, atualização 58%, cobertura GTFS 88%, importador 85%. Meta por módulo não atingida devido à atualização.
[Homologação 47828585184](https://github.com/lucasgesini45-coder/Global-solution-Citizen-tech/actions/runs/47828585184): 12/12 respostas, p95 2,22s (amostra de 12, backend com provedor, sem geocodificação); menor 0,91s. Não equivale a teste de carga ou aprovação independente. [Atualização 47828585211](https://github.com/lucasgesini45-coder/Global-solution-Citizen-tech/actions/runs/47828585211): sucesso.
Correções posteriores: testes de fluxo completo da coleta e publicação regional autorizada (I/O simulado), segurança de download e erros, duplicidade de tarifa em dinheiro rejeitada, verificação de 85% por módulo sem arredondamento na CI. Nova medição pendente de execução. Nenhum merge/deploy.

## Revisão documental independente (07/12/2026)
[Homologação independente das 12 viagens](homologacao-independente-pessoa2.md): artefato 16062429633 da execução 47829704381; 12/12 revisadas, 8/12 com tarifa calculada compatível com fonte oficial, 4/12 sem total, 0/12 aprovação integral. P95 1,365 s. CI 47829704353: 266 aprovados, 8/8 módulos acima de 85%, cobertura de linhas 1115/1241 (89,85%).

## Consolidação — base 409e512
Consulte [aceite-final-pessoa2.md](aceite-final-pessoa2.md) para a matriz atual de aceite, evidências da última CI e riscos. As medições anteriores acima são históricas, não resultados atuais. Cache de geocodificação passa a ter TTL e limite de resposta HTTP explícito em correção posterior, com testes específicos; aguardar nova CI para confirmar.
