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
