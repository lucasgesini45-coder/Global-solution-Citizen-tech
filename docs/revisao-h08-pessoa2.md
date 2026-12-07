# H08 — revisão da baldeação e divergência horária
Data 07/12/2026. Evidências fixas: aquisição 16082180191, homologação 16078169170 (bc91ea8); não são novas consultas em tempo real.
 
## Investigação
Foram comparadas as sete alternativas com exatamente dois ônibus (ARTESP seguido de SPTrans). O critério de auditoria escolhido é identidade da partida no ponto inicial, linha, sentido, sequência integral de paradas, calendário e diferença máxima de 60 segundos entre horários intermediários; é tolerância técnica de comparação, não norma oficial. A margem inclui os 120 segundos de caminhada da resposta Transitous. O GTFS municipal por frequência não comprova minuto exato. Não misturar horários de viagens de origens diferentes.
 
| Alternativa original | Linhas | Diferença embarque/desembarque (s) | Situação |
|---|---|---:|---|
| 5 | 563 + 707A-10 | -289 / -251 | partida divergente |
| 6 | 563 + 707A-10 | +611 / +626 | conexão incompatível |
| 12 | 558 + 707A-10 | -270 / -246 | partida divergente |
| 13 | 558 + 707A-10 | -270 / -246 | partida divergente |
| 14 | 563 + 707A-10 | -289 / -274 | partida divergente |
| 15 | 558 + 675K-10 | -270 / -246 | partida divergente |
| 16 | 563 + 675K-10 | +11 / +26 | compatível condicionada |
 
A alternativa 6 usava saída do ponto inicial 13:05, sem candidato com essa saída e sequência no GTFS ARTESP de 03/12. O candidato mais próximo desembarca 14:37:26; caminhada de dois minutos torna o embarque sugerido 14:30 incompatível (margem -566 s). Isso comprova divergência entre as duas evidências, não a causa interna no provedor nem uma falha universal do roteador.
 
## Alternativa de referência revisada: 16
563, trip ARTESP 593_WD_24_672296, saída do ponto inicial 13:30 em ambas as fontes, serviço WD, direção 0. Terminal Municipal de Embu-Guaçu (11611) 13:41:11 → Estrada M'Boi Mirim 4031 (1332) 14:52:26; 52 paradas incluindo extremos. Transitous 13:41:00–14:52:00. Caminhada informada pelo provedor de 38 m, 120 s até Manoel Lopes C/B. Pronto para embarque estimado 14:54:26, margem de 34 s para o horário de 14:55 informado pelo Transitous na 675K-10; frequência GTFS de 360 s, sem exact_times=1. Margem pequena: não assegurar conexão, aguardar próxima circulação se necessário. Desembarque app Al. Sto. Amaro 169 às 15:24, chegada estimada 15:35, caminhada total app 745 m. Não substituir horários oficiais por valores estimados de frequência. Referência tarifária R$ 10,70 (TOP + BU, sem TDI), total continua nulo.
 
Fontes: [EMTU 563](https://www.emtu.sp.gov.br/sistemas/linha/resultado1.htm?numlinha=51492), [SPTrans 675K](https://www.sptrans.com.br/noticias/sptrans-remaneja-linhas-no-terminal-jardim-angela/), [SPTrans tarifas](https://www.sptrans.com.br/tarifas). A página da EMTU informa horários do ponto inicial; o GTFS ARTESP contém horários intermediários interpolados.
 
## Reprodução
`python -m backend.tests.homologacao.revisar_h08 github-actions-artifact-16082180191.zip github-actions-artifact-16078169170.zip --saida revisao-h08.json`
 
O cruzamento local dos arquivos originais selecionou somente alternativa 16 como compatível condicionada. Adicionados utilitário offline e regressões; não altera ranking ou horários em produção. Nova CI pendente. H08 continua sem homologação independente integral: falta confirmar caminhada, passagem municipal e débito. Não modificar a evidência original da alternativa 6; o relatório anterior é histórico. Sem merge, deploy ou importação.
