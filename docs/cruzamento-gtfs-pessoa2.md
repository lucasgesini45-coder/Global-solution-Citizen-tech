# Cruzamento GTFS — 12 viagens Pessoa 2
Data: 07/12/2026. Base de aquisição: 4a73485. Evidência de viagens: bc91ea8. Escopo São Paulo e RMSP, sem importação, merge ou deploy.

## Evidências
- [Aquisição GTFS 47866715720](https://github.com/lucasgesini45-coder/Global-solution-Citizen-tech/actions/runs/47866715720), [artefato 16082180191](https://github.com/lucasgesini45-coder/Global-solution-Citizen-tech/actions/runs/47866715720/artifacts/16082180191). SHA256 dos ZIP internos recalculados e conferidos: SPTrans 069da0a9baaadff5bc9ff1a1b427ffb275b800fcfcc284f1e5ddc3b970abb75d; ARTESP 906ef1c88c4cdfdc5836ceb8c47b1236067009a7e8e73971d200e63191ae9bc9.
- [Homologação 47863048381](https://github.com/lucasgesini45-coder/Global-solution-Citizen-tech/actions/runs/47863048381), [artefato 16078169170](https://github.com/lucasgesini45-coder/Global-solution-Citizen-tech/actions/runs/47863048381/artifacts/16078169170). Mantidos os índices de alternativas da revisão documental anterior, de H01 a H12: 5,1,5,1,1,1,1,6,4,11,1,2.
- SPTrans: 1367 linhas, 22280 paradas, 2268 templates de viagem, 99246 stop_times, 40316 registros de frequência, todos sem exact_times. Feed arquivado 07/12, agency_url versão 061226; respostas Transitous versão 051226. ARTESP: 824 linhas, 25105 paradas, 86821 viagens, 4552975 stop_times; versão 20261203. Nenhum dos dois contém calendar_dates.txt. Nenhuma das 17 linhas necessárias ausente.

## Método
Recuperar itinerário bruto correspondente às etapas selecionadas pelo modo, routeId, nomes de origem/destino e timestamps. Remover somente prefixos conhecidos br-sao-paulo_ e br-ARTESP_ dos IDs. Cruzar routes, trips, stops, stop_times e calendar. Exigir presença de embarque e desembarque em ordem crescente, comparar sequência integral de stop IDs (incluindo intermediários), direction_id e headsign normalizado. Para SPTrans, calcular início inferido da viagem subtraindo do horário de embarque o deslocamento temporal entre a primeira parada e a parada de embarque no template, confrontar com start_time/end_time em frequencies.txt e comparar duração relativa. A grade modular não é critério de exatidão quando exact_times está ausente. Para ARTESP, comparar horários absolutos do candidato ativo com mesmo sentido e sequência, escolhendo menor diferença máxima entre embarque e desembarque. H03 e H11 são consultas programadas para 12/12/2026; demais 07/12. Datas de serviço e horários em America/Sao_Paulo. Não é medição de operação real.

## Resultados executados localmente sobre os ZIP originais
| Caso | Linha | Direção GTFS | Sentido | Paradas na etapa | Duração app / GTFS (s) | Frequência ou horário GTFS BRT |
|---|---|---:|---|---:|---|---|
| H01 | 702U-10 | 0 | Term. Pq. D. Pedro II | 2 | 120 / 150 | 900 s |
| H02 | 6007-10 | 1 | Term. Capelinha | 7 | 780 / 828 | 720 s |
| H02 | 647P-10 | 0 | Term. Pinheiros | 2 | 120 / 153 | 900 s |
| H03 | 809D-10 | 1 | Cohab Educandário | 3 | 240 / 266 | 900 s |
| H03 | 809L-10 | 0 | Lapa | 18 | 1980 / 2006 | 600 s |
| H04 | METRÔ L1 | 0 | Tucuruvi | 11 | 1140 / 1120 | 120 s |
| H05 | METRÔ L2 | 1 | Vila Prudente | 8 | 1020 / 1050 | 120 s |
| H06 | CPTM L11 | 0 | Estudantes | 2 | 360 / 360 | 420 s |
| H07 | CPTM L08 | 0 | Amador Bueno | 5 | 1680 / 1680 | 480 s |
| H08 | 563 | 0 | São Paulo (Metrô Capão Redondo) | 52 | 4260 / 4275 | 13:26:11–14:37:26 |
| H08 | 707A-10 | 0 | Metrô Pça. da Árvore | 12 | 1440 / 1441 | 600 s |
| H09 | 056 | 0 | São Paulo (Metrô Campo Limpo) | 42 | 3600 / 3578 | 13:53:44–14:53:22 |
| H10 | 857R-10 | 0 | Aclimação | 16 | 2040 / 2040 | 900 s |
| H10 | METRÔ L4 | 1 | Luz | 8 | 960 / 980 | 180 s |
| H11 | 695T-10 | 0 | Metrô Vl. Mariana | 2 | 120 / 168 | 1200 s |
| H11 | METRÔ L5 | 1 | Chácara Klabin | 15 | 2520 / 2520 | 480 s |
| H11 | METRÔ L1 | 0 | Tucuruvi | 8 | 780 / 784 | 120 s |
| H12 | CPTM L09 | 0 | Varginha | 6 | 900 / 900 | 420 s |
| H12 | METRÔ L4 | 1 | Luz | 5 | 540 / 560 | 180 s |

19/19 etapas com linha, sequência completa de stop IDs, direction_id, headsign e calendário base correspondentes. 224 ocorrências de paradas, incluindo repetidas entre etapas. Coordenadas dos 38 extremos: distância máxima 0,3 m arredondada a um decimal. 17/17 etapas SPTrans com janela de frequência compatível, maior diferença de duração relativa 48 s; não comprova minuto de passagem. A agência do feed não comprova concessionária.

## Divergências
- H08: 563, stop_ids 11611 e 1332; Transitous tripId 20261207_13:05_br-ARTESP_593_WD_24_651485, app 13:16–14:27; candidato GTFS ativo 593_WD_23_672296, service WD, direction 0, stop_sequence 8–59, 13:26:11–14:37:26. Diferenças +611 s no embarque e +626 s no desembarque, duração +15 s. Não substituir automaticamente o horário, nem assumir conexão válida com 707A-10 às 14:30. Se o candidato mais próximo for utilizado, o ônibus seguinte originalmente indicado antecede o desembarque. Recalcular alternativa ou verificar versão do feed antes de homologar cronologia entre fontes.
- H09: 056, stop_ids 3542 e 11305; Transitous tripId 20261207_13:45_br-ARTESP_4868_WD_17_651740, app 13:53–14:53; candidato GTFS 4868_WD_17_664431, service WD, direction 0, stop_sequence 6–47, 13:53:44–14:53:22. Diferenças +44 s / +22 s, duração -22 s. Compatibilidade aproximada, não identidade da viagem.
- H12: os pontos e sentidos de L9/L4 coincidem, mas a transferência a pé em Pinheiros continua sem geometria/distância fornecida. Não desenhar reta artificial.

## Parecer
12/12 itinerários corroborados documentalmente pelo GTFS. 19/19 etapas com calendário base, não comprovação de exceções ou operação. 17/17 janelas de frequência compatíveis e H09 aproximado; H08 tem divergência material de horário e conexão. 9/12 valores totais compatíveis e 3/12 condicionados na revisão anterior. Dados de caminhada, área paga, horários efetivos e exceções continuam pendentes. O GTFS da SPTrans foi obtido em espelho e pode compartilhar a origem de dados com Transitous; cruzamento confirma consistência entre versões, não independência integral. 0/12 sob critério integral original, sem rebaixar critério para forçar aceite. Relatório documental; nenhum código de produção alterado.

## Revisão H08 — alternativa substituída na auditoria
[Revisão da H08](revisao-h08-pessoa2.md): alternativa 6 rejeitada para aceite cruzado. Alternativa 16 (563 + 675K-10) tem saída inicial coincidente, diferenças +11/+26 s e margem de 34 s após caminhada estimada. Horário municipal por frequência e tarifa condicionados; sem homologação integral. Os números anteriores permanecem como evidência histórica.
