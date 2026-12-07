# Homologação Pessoa 2 — protocolo e evidências

Status inicial: 0/12 aprovadas. Consulta direta no ambiente de desenvolvimento bloqueada por DNS/rede; não constitui falha confirmada do Transitous. Workflow de PR executa consultas reais e salva respostas brutas, geocodificação, entrada, saída da aplicação, diagnóstico e erros, sem aprovar automaticamente. Rodar localmente: python -m backend.tests.homologacao.consultar_viagens. Nenhuma credencial necessária. Fonte: https://transitous.org/api/ e https://www.sptrans.com.br/tarifas; regras estudantis: https://estudante.dc.sptrans.com.br/.

| ID | Origem | Destino | Categoria |
|---|---|---|---|
| H01 | Praça da Sé, São Paulo | Terminal Parque Dom Pedro II, São Paulo | municipal |
| H02 | Terminal Santo Amaro, São Paulo | Terminal João Dias, São Paulo | municipal |
| H03 | Terminal Pinheiros, São Paulo | Terminal Lapa, São Paulo | municipal |
| H04 | Estação Sé, São Paulo | Estação Tucuruvi, São Paulo | metro |
| H05 | Estação Paraíso, São Paulo | Estação Vila Prudente, São Paulo | metro |
| H06 | Estação Luz, São Paulo | Estação Brás, São Paulo | trem |
| H07 | Estação Osasco, Osasco | Estação Carapicuíba, Carapicuíba | trem |
| H08 | Praça da Igreja Matriz, Embu-Guaçu | Terminal Santo Amaro, São Paulo | intermunicipal |
| H09 | Largo 21 de Abril, Embu das Artes | Terminal Campo Limpo, São Paulo | intermunicipal |
| H10 | Terminal Campo Limpo, São Paulo | Estação Trianon-Masp, São Paulo | integracao |
| H11 | Terminal Capelinha, São Paulo | Estação Sé, São Paulo | integracao |
| H12 | Estação Osasco, Osasco | Estação Consolação, São Paulo | integracao |

Aprovação exige conferir coordenadas provisórias, modalidade/categoria, embarques, desembarques, horários e linhas contra fonte oficial independente, tarifa e elegibilidade, baldeações, geometria e cobertura. Os casos H08/H09 refinam os pontos vagos do PRD; H10 usa estação na Paulista. H03/H11 consultam sábado programado; outros usam o horário da execução. Não equivale a viagens físicas realizadas. Respostas incompletas ou categorias incompatíveis permanecem pendentes. Tarifas indisponíveis devem ser sinalizadas, não inferidas. O workflow não faz merge/deploy.


## Rodada 1 — execução 47822315293
209 testes backend aprovados e typecheck aprovado (47822315190). 11/12 consultas responderam, 161 alternativas, 49 tarifas calculadas, 140 geometrias completas. Artefato 16060875949. Nenhuma aprovação independente. Falhas: H08 sem geocodificação; H04/H05/H07/H11/H12 com pontos incorretos; várias respostas anteriores à partida (H01, H02, H04–H07, H10, H12); agência SPTRANS em linhas ferroviárias identificadas por routeId e routeShortName; ARTESP sem catálogo por linha; caminhada de transferência sem geometria. H02 recebeu horários de domingo apesar de consulta na segunda, invalidando a tarifa zero. Não contabilizar os preços como homologados.

## Rodada 2 — correções
Partida em UTC sem microssegundos, arriveBy=false, rejeição de itinerários anteriores à partida explícita. Pontos fixos com fonte registrada para Sé, Tucuruvi, Vila Prudente, Osasco, Consolação e terminal de Embu-Guaçu (substitui praça H08); demais candidatos filtrados por nome. Reconhecimento tarifário ferroviário limitado a identificadores observados do feed SPTrans, sem atribuir concessionária. Diagnóstico da categoria esperada. ARTESP e geometrias ausentes continuam indisponíveis quando não comprovadas; múltiplos embarques ferroviários continuam sem total confirmado se área paga não comprovada. Rodada 2 pendente de resultado e revisão independente.
