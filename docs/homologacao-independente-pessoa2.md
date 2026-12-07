# Homologação independente — Pessoa 2 — 07/12/2026

## Evidência original
Commit auditado: `a77895607f1a501b3ed590a8c372cdf5dc60f018`. [Workflow 47829704381](https://github.com/lucasgesini45-coder/Global-solution-Citizen-tech/actions/runs/47829704381), artefato 16062429633, SHA-256 do artefato registrado pelo GitHub: cb8a0578c2c7f99feed73c42849af7da8c9554285ac49fd656576fbda42244fa. Arquivos H01–H12, resumo e métricas. 12/12 consultas retornaram alternativas; p95 1,365 s (12 amostras, sem geocodificação). Nenhuma consulta foi simulada. Revisão documental, não viagem física.

Uma alternativa por cenário, preferindo categoria, geometria e tarifa disponíveis; índice abaixo inicia em 1. Horários locais BRT, programados pelo provedor, não registros de passagem. H03 e H11: 12/12/2026 (sábado, futuro na data de verificação); demais: 07/12/2026. Perfil comum; TOP em H08/H09, BU nos demais. Todas as alternativas selecionadas têm cronologia consistente; H12 não possui geometria completa nem distância de caminhada confirmada.

| ID | Alternativa | Origem → destino | Linhas | Partida–chegada BRT | Duração | Caminhada | Baldeações | Total app |
|---|---:|---|---|---|---:|---:|---:|---|
| H01 | 1 | Praça da Sé → Terminal Pq. D. Pedro II | 702U-10 | 10:26–10:37 | 11 min | 600 m | 0 | R$ 5,30 |
| H02 | 1 | Terminal Santo Amaro → Terminal João Dias | 6007-10, 6450-10 | 10:27–10:50 | 23 min | 511 m | 1 | R$ 5,30 |
| H03 | 5 | Terminal Pinheiros → Terminal Lapa | 809D-10, 809L-10 | 10:13–11:08 | 55 min | 1216 m | 1 | R$ 5,30 |
| H04 | 1 | Sé → Tucuruvi | L1 | 10:25–10:46 | 21 min | 37 m | 0 | R$ 5,40 |
| H05 | 1 | Paraíso → Vila Prudente | L2 | 10:26–10:47 | 21 min | 168 m | 0 | R$ 5,40 |
| H06 | 1 | Luz → Brás | L11 | 10:26–10:34 | 8 min | 46 m | 0 | R$ 5,40 |
| H07 | 1 | Osasco → Carapicuíba | L8 | 10:29–11:02 | 33 min | 256 m | 0 | R$ 5,40 |
| H08 | 5 | Terminal Rodoviário Embu-Guaçu → Terminal Santo Amaro | 563, 707A-10 | 11:05–12:55 | 110 min | 745 m | 1 | indisponível |
| H09 | 3 | Largo 21 de Abril → Terminal Campo Limpo | 056 | 10:54–12:05 | 71 min | 699 m | 0 | indisponível |
| H10 | 13 | Terminal Campo Limpo → Trianon-Masp | 857R-10, L4 | 10:58–12:15 | 77 min | 1819 m | 1 | R$ 9,38 |
| H11 | 1 | Terminal Capelinha → Sé | 695T-10, L5, L1 | 10:18–11:25 | 67 min | 568 m | 2 | indisponível |
| H12 | 3 | Osasco → Consolação | L9, L4 | 10:41–11:16 | 35 min | desconhecida | 1 | indisponível |

## Fontes independentes e conclusão por cenário

Tarifas e limites de integração BU: https://www.sptrans.com.br/tarifas (vigência publicada desde 06/01/2026; 530/540/938 centavos para comum). Validação de valores condicionada a uma nova cadeia tarifária, não débito efetivo. Não confundir o campo agencyName do feed com concessionária.

- **H01:** [SPTrans 702U-10](https://www.sptrans.com.br/informativos/oeste/desvios-de-itinerarios-na-regiao-central/72665/) confirma serviço para Terminal Pq. D. Pedro II. Embarque Sé/Bombeiros 10:30, desembarque R. Dr. Bittencourt Rodrigues 10:32 no artefato. Linha e tarifa compatíveis; parada e passagem exatas não reproduzidas no portal independente.
- **H02:** [SPTrans 6007](https://www.sptrans.com.br/informativos/sudoeste/desvio-de-itinerario-em-santo-amaro/69295/), [Terminal João Dias](https://www.sptrans.com.br/noticias/terminal-joao-dias-recebe-cobertura-na-plataforma-externa/). 6007 10:30–10:41, 6450 10:45–10:48. Duas linhas municipais dentro da janela BU; pontos, operação específica e horários exatos não comprovados.
- **H03:** [SPTrans 809D/809L](https://www.sptrans.com.br/informativos/eventos/carnaval-2026/desvios-de-itinerarios-na-vila-madalena-pinheiros-butanta-lapa-e-perdizes/67606/). 10:15–10:19 e 10:25–10:58. Linhas e regra de tarifa compatíveis; informativo de evento não equivale ao calendário de 12/12. Pendente programação de sábado e pontos exatos.
- **H04:** [Linha 1](https://www.metro.sp.gov.br/sua-viagem/linhas-estacoes/linha-1-azul/), [horários](https://www.metro.sp.gov.br/sua-viagem/horarios/). Sé 10:26, Tucuruvi 10:45. Estações, faixa operacional e tarifa compatíveis. Minuto de passagem e caminhada não confirmados independentemente.
- **H05:** [Linha 2](https://www.metro.sp.gov.br/pt_BR/sua-viagem/linhas-estacoes/linha-2-verde/), [horários](https://www.metro.sp.gov.br/sua-viagem/horarios/). Paraíso 10:29, Vila Prudente 10:46. Estações, faixa operacional e tarifa compatíveis; minutos/caminhada pendentes.
- **H06:** [CPTM linhas e estações](https://www.cptm.sp.gov.br/cptm/sua-viagem/linhas-e-estacoes/). Luz 10:27, Brás 10:33, Linha 11. Estações e tarifa compatíveis; minutos e caminhada não confirmados.
- **H07:** [ViaMobilidade 8/9](https://trilhos.motiva.com.br/viamobilidade8e9/sobre/), [guia de uso](https://trilhos.motiva.com.br/viamobilidade8e9/guia-de-uso/). Osasco 10:30, Carapicuíba 10:58. Linha, tarifa e faixa de operação compatíveis. Identificar concessionária ViaMobilidade, não rotular como operada pela CPTM só porque route_short_name contém CPTM. Minutos/caminhada pendentes.
- **H08:** [EMTU 563](https://www.emtu.sp.gov.br/sistemas/linha/resultado1.htm?numlinha=51492) confirma Terminal Municipal de Embu-Guaçu, Estrada M'Boi Mirim e tarifa integral R$ 5,40; [SPTrans 707A](https://www.sptrans.com.br/informativos/sul/desvios-de-itinerarios-na-regiao-de-santo-amaro/64266/). 563 11:06–12:17, 707A 12:20–12:44. Não confirmar total com TOP sozinho; requer condições/cartões de ambos os sistemas. A soma nominal não comprova valor integrado.
- **H09:** [EMTU 056](https://www.emtu.sp.gov.br/sistemas/linha/resultado1.htm?numlinha=52390) confirma Rua Luiz Almeida Carvalho e Rua Doutor Joviano Pacheco de Aguirre, tarifa integral R$ 7,20, dias úteis/sábado/domingo. Embarque 10:58, desembarque 11:58. Horários oficiais são do ponto inicial, não intermediário. Revisar catálogo (registro 056 sem seção identificada ainda não validado no motor) e confirmar identidade/ausência de seção antes de liberar total TOP. A fonte publica também integração especial L5 R$ 7,20 / VT R$ 7,72, que deve ser revista no catálogo.
- **H10:** [SPTrans 857R](https://www.sptrans.com.br/informativos/oeste/desvios-de-itinerarios-na-regiao-da-av-paulista/68056/), [ViaQuatro estações](https://trilhos.motiva.com.br/linha-4-amarela/estacoes/). 857R 11:00–11:34, Vila Sônia→Paulista 11:39–11:55. BU R$ 9,38 compatível; conferir parada Heitor dos Prazeres, caminhada longa ao destino e passagem exata.
- **H11:** [SPTrans 695T](https://www.sptrans.com.br/informativos/sudoeste/obras-no-terminal-capelinha/70539), [ViaMobilidade Linha 5](https://trilhos.motiva.com.br/linha-5-lilas/duvidas-frequentes/). 695T 10:20–10:22, Campo Limpo→Santa Cruz 10:27–11:09, Santa Cruz→Sé 11:11–11:24. Interligação Santa Cruz documentada. R$ 9,38 como referência condicionada a um único acesso pago ferroviário com BU; motor ainda retorna nulo. Calendário específico de sábado, área paga e pontos pendentes.
- **H12:** [ViaMobilidade 8/9 guia](https://trilhos.motiva.com.br/viamobilidade8e9/guia-de-uso/) confirma integração gratuita em Pinheiros com L4, [ViaQuatro Paulista](https://trilhos.motiva.com.br/linha-4-amarela/estacoes/paulista/) confirma conexão com Consolação L2. L9 10:42–10:57, L4 11:01–11:10. R$ 5,40 referência se transferências internas sem nova cobrança; não confirmar sem prova do percurso. Geometria incompleta, distância a pé nula, identidade estação Paulista/Consolação deve ser validada. Corrigir tratamento sem fabricar caminho.

## Parecer

12/12 revisados documentalmente, 8/12 com total calculado compatível com regra tarifária oficial, 4/12 com total indisponível. 0/12 aprovados integralmente sob critérios originais do PRD: falta confirmação independente dos pontos/horários específicos e caminhada; H03/H11 são consultas futuras. Publicações de desvios comprovam existência de linha, não itinerário vigente na data. Não declarar passagem efetiva, débito real ou cobertura completa. Próximas ações: conferir dados de serviço regionais e pontos com horários oficiais; revisar 056; distinguir operador ferroviário; modelar transferência interna oficialmente documentada e condicionada; tratar geometria H12 sem inventar. Preservar valores desconhecidos nulos e repetir CI se houver mudanças de código.

Nenhum merge/deploy. Relatório documental apenas; não altera regras tarifárias.
