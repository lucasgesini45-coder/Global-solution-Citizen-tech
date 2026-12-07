# PRD — Citizen Tech | Mobilidade Urbana
## Pessoa 2 — Transporte, trajetos e tarifas

| Identificação | Informação |
|---|---|
| Projeto | Global Solution — Citizen Tech |
| Versão | 1.0 |
| Data | 07/12/2026 |
| Responsável | Pessoa 2 |
| Status | Validação técnica web aprovada na base 409e512; aceite integral pendente — ver relatório |
| Prioridade | Alta |
| Escopo inicial | São Paulo e região metropolitana |

## 1. Contextualização
O Citizen Tech auxilia no planejamento de deslocamentos por transporte público e caminhada. O módulo já consulta trajetos, identifica linhas, importa GTFS e possui cálculo acadêmico de tarifas. Este PRD estabelece os requisitos para concluir a confiabilidade de tarifas, horários, trajetos, comparação e cobertura.

## 2. Objetivo
Permitir escolhas de transporte com informações confiáveis sobre tarifas reais, duração, caminhada, partida, chegada, linhas, embarques, desembarques, baldeações, integrações e cobertura. Nunca gerar informações fictícias para compensar dados ausentes.

## 3. Estado atual
Checklist informada pelo responsável, ainda não auditada (5 de 10 itens, sem ponderação de complexidade).

### Implementado
- [x] Consulta de caminhada, ônibus, metrô e trem.
- [x] Exibição de etapas e linhas quando informadas pelo provedor.
- [x] Preferência por menos caminhada.
- [x] Importador GTFS e motor acadêmico de tarifas.
- [x] Consulta de tarifas reais quando disponíveis.

### Pendente
- [ ] Conectar tarifas confiáveis por operador, pagamento, perfil e integração.
- [ ] Conferir horários, embarques, desembarques e baldeações.
- [ ] Homologar pelo menos 12 viagens reais.
- [ ] Melhorar comparação de alternativas sem inventar preços ou percursos.
- [ ] Validar cobertura e atualização dos dados de transporte.

## 4. Arquitetura proposta
Reutilizar a arquitetura existente; confirmar os componentes e contratos na auditoria.

```mermaid
flowchart TD
    A[React Native / Expo] --> B[Python / FastAPI]
    B --> C[Motor de rotas]
    B --> D[Motor tarifário]
    B --> E[Validador]
    C --> F[Camada de integração e normalização]
    D --> F
    E --> F
    F --> G[Transitous / MOTIS]
    F --> H[GTFS]
    F --> I[Fontes oficiais]
    F --> J[OpenRouteService / OpenStreetMap]
```

| Tecnologia | Responsabilidade |
|---|---|
| Python | Regras de negócio |
| FastAPI | Comunicação backend/frontend |
| React Native / Expo | Interface |
| Transitous / MOTIS | Planejamento de transporte público |
| OpenStreetMap | Dados geográficos |
| OpenRouteService | Percursos de caminhada |
| GTFS | Linhas, horários, paradas e serviços |
| Pytest | Testes automatizados |

## 5. Requisitos funcionais

### RF01 — Integração de tarifas reais (P0)
Camada centralizada de tarifas por operador, município, modalidade, pagamento, perfil, integração e vigência.

Fontes candidatas: SPTrans; EMTU/órgãos responsáveis; Metrô de São Paulo; CPTM; concessionárias; GTFS; prefeituras. Confirmar autoridade, disponibilidade e vigência antes de usar.

Modelo de registro não confirmado:

```json
{
  "operator_id": null,
  "operator_name": null,
  "municipality": null,
  "transport_mode": "BUS",
  "fare_amount": null,
  "currency": "BRL",
  "payment_method": null,
  "passenger_profile": "regular",
  "integration_rules": [],
  "valid_from": null,
  "valid_until": null,
  "source_url": null,
  "verified_at": null,
  "status": "unavailable"
}
```

Critérios de aceite:
- [ ] Identificar operador e consultar tarifa correspondente.
- [ ] Diferenciar formas de pagamento e perfis.
- [ ] Registrar fonte e vigência.
- [ ] Não retornar valores fictícios.

### RF02 — Motor de integração tarifária (P0)
Suportar ônibus + ônibus, ônibus + metrô, ônibus + trem, metrô + trem, limites de utilização, janelas de integração, descontos por perfil e restrições de cartões, somente quando comprovados.

Fluxo: receber etapas → identificar operadores e tarifas → verificar regras → calcular total confirmado se todas as condições forem conhecidas; caso contrário, apresentar custo parcial ou indisponível.

- [ ] Aplicar somente integrações comprovadas.
- [ ] Evitar cobranças duplicadas indevidas.
- [ ] Não aplicar descontos não verificados.
- [ ] Diferenciar custo confirmado, parcial e indisponível.
- [ ] Explicar a composição do valor.

### RF03 — Validação de horários e trajetos (P1)
Cada alternativa deve apresentar, quando informado pelo provedor: partida, chegada, local e horário de embarque e desembarque, linha oficial, sentido, caminhada (distância/duração), espera, quantidade e local de baldeações e duração total. Distinguir dados programados de tempo real.

- [ ] Nenhuma duração negativa.
- [ ] Nenhum desembarque anterior ao embarque.
- [ ] Nenhuma baldeação com horários incompatíveis.
- [ ] Modalidades identificadas corretamente.
- [ ] Informações ausentes sinalizadas.
- [ ] Calendários de operação respeitados.

### RF04 — Comparação inteligente de alternativas (P1)

| Classificação | Regra |
|---|---|
| Mais rápido | Menor duração total |
| Mais econômico | Menor tarifa total confirmada |
| Menos caminhada | Menor distância a pé |
| Menos baldeações | Menor número de trocas |

Uma alternativa pode receber várias classificações. A interface deve apresentar origem, destino, seletor de preferências, sequência de modalidades, duração, caminhada, baldeações e situação tarifária.

- [ ] Ordenar corretamente e permitir seleção por preferência.
- [ ] Remover alternativas efetivamente duplicadas.
- [ ] Não classificar tarifa desconhecida como mais econômica.
- [ ] Não gerar trajetos inexistentes.
- [ ] Exibir detalhes completos disponíveis.

### RF05 — Cobertura e atualização GTFS (P1)

| Arquivo | Finalidade |
|---|---|
| agency.txt | Operadores |
| stops.txt | Pontos e estações |
| routes.txt | Linhas |
| trips.txt | Viagens |
| stop_times.txt | Horários |
| calendar.txt | Dias de operação |
| calendar_dates.txt | Exceções |
| shapes.txt | Geometria |
| fare_attributes.txt | Tarifas legadas |
| fare_rules.txt | Regras legadas |
| fare_products.txt | Produtos Fares V2 |
| fare_leg_rules.txt | Regras por etapa |
| fare_transfer_rules.txt | Integrações |
| feed_info.txt | Metadados e vigência |

Respeitar a obrigatoriedade definida pela especificação GTFS e pela fonte. Registrar última importação, validade, operadores, municípios, quantidade de linhas e paradas, registros inválidos, disponibilidade tarifária e status.

Estados: disponível (dados válidos), parcial (informações incompletas), desatualizado (fora da vigência ou política de atualização), indisponível (sem fonte válida).

## 6. Requisitos não funcionais

| ID | Requisito | Meta proposta |
|---|---|---|
| RNF01 | Desempenho | 95% das consultas em até 5 s com provedores operacionais |
| RNF02 | Confiabilidade | Zero tarifas ou rotas fictícias |
| RNF03 | Disponibilidade | Tratar indisponibilidade dos provedores |
| RNF04 | Segurança | Credenciais em variáveis de ambiente |
| RNF05 | Manutenibilidade | Separar regras e integrações |
| RNF06 | Testabilidade | Cobertura mínima de 85% nos módulos críticos novos |
| RNF07 | Rastreabilidade | Fonte e data de verificação |
| RNF08 | Compatibilidade | Preservar funcionalidades |
| RNF09 | Usabilidade | Informações claras e acessíveis |
| RNF10 | Resiliência | Timeout, cache com validade e tratamento de falhas |
| RNF11 | Privacidade | Minimizar armazenamento de localizações pessoais |

Metas de desempenho e cobertura dependem de medição real.

## 7. Regras de negócio
- RN01: Não inventar tarifas.
- RN02: Tarifa desconhecida não é gratuita.
- RN03: Não apresentar dados vencidos como atuais.
- RN04: Integrações obedecem a regras oficiais verificadas.
- RN05: Trajetos devem vir de fontes válidas.
- RN06: Respeitar fuso horário da operação.
- RN07: Perfis especiais exigem critérios de elegibilidade.
- RN08: Falha de provedor não autoriza fabricar dados.
- RN09: Descartar alternativas impossíveis.
- RN10: Comunicar ausência de cobertura.
- RN11: Custo parcial não é custo total.
- RN12: Horário programado não é horário em tempo real.

## 8. Contrato de API proposto
Preservar compatibilidade com endpoints existentes.

| Método | Endpoint | Finalidade |
|---|---|---|
| POST | /api/routes/plan | Planejar viagens |
| POST | /api/fares/calculate | Calcular tarifas |
| GET | /api/fares/operators | Operadores |
| GET | /api/fares/profiles | Perfis |
| GET | /api/fares/payment-methods | Pagamentos |
| GET | /api/transport/coverage | Cobertura |
| GET | /api/transport/data-status | Atualização |
| GET | /api/health | Saúde |

Exemplo de requisição (coordenadas ilustrativas):
```json
{
  "origin": {"latitude": -23.5505, "longitude": -46.6333},
  "destination": {"latitude": -23.5614, "longitude": -46.6559},
  "transport_modes": ["WALK", "BUS", "SUBWAY", "RAIL"],
  "preference": "less_walking",
  "passenger_profile": "regular",
  "payment_method": null
}
```

Resposta para tarifa indisponível:
```json
{
  "fare": {
    "total": null,
    "currency": "BRL",
    "status": "unavailable",
    "source": null,
    "integration_applied": null,
    "message": "Tarifa não confirmada."
  }
}
```
Usar null para dados desconhecidos, nunca zero como substituto.

## 9. Estrutura técnica proposta
```text
backend/
  src/
    routes/
      planner.py
      validator.py
      comparator.py
    fares/
      models.py
      calculator.py
      integrations.py
      repository.py
      providers/
    gtfs/
      importer.py
      validator.py
      coverage.py
      freshness.py
    providers/
      transitous.py
      openrouteservice.py
  tests/
    unit/
    integration/
    homologation/
```
Referência arquitetural, não uma obrigação de reorganizar o código existente.

## 10. Homologação de 12 viagens reais
Cenários candidatos, ainda não executados. Confirmar origem e destino exatos e viabilidade das modalidades.

| ID | Origem | Destino | Modalidade | Status |
|---|---|---|---|---|
| H01 | Praça da Sé | Terminal Parque Dom Pedro II | Ônibus | Pendente |
| H02 | Terminal Santo Amaro | Terminal João Dias | Ônibus | Pendente |
| H03 | Terminal Pinheiros | Terminal Lapa | Ônibus | Pendente |
| H04 | Estação Sé | Estação Tucuruvi | Metrô | Pendente |
| H05 | Estação Paraíso | Estação Vila Prudente | Metrô | Pendente |
| H06 | Estação Luz | Estação Brás | Trem | Pendente |
| H07 | Estação Osasco | Estação Carapicuíba | Trem | Pendente |
| H08 | Embu-Guaçu | Terminal Santo Amaro | Intermunicipal | Pendente |
| H09 | Embu das Artes | São Paulo | Intermunicipal | Pendente |
| H10 | Terminal Campo Limpo | Avenida Paulista | Integração | Pendente |
| H11 | Terminal Capelinha | Estação Sé | Integração | Pendente |
| H12 | Estação Osasco | Estação Consolação | Integração | Pendente |

### Evidências obrigatórias
Origem/destino exatos, data e hora, provedor, linhas e operadores, embarques e desembarques, horários programados ou em tempo real, duração, caminhada, baldeações, tarifa e fonte, resultado esperado e obtido, evidências e status. Confrontar consultas reais com fontes oficiais ou independentes. Variar dias úteis, finais de semana e horários. Não usar simulações como evidência real.

## 11. Plano de testes
| ID | Cenário | Resultado esperado |
|---|---|---|
| T01 | Tarifa conhecida | Valor confirmado |
| T02 | Tarifa desconhecida | Indisponível |
| T03 | Tarifa vencida | Não apresentar como vigente |
| T04 | Integração válida | Aplicar regra |
| T05 | Integração inválida | Não aplicar desconto |
| T06 | Estudante | Aplicar apenas regra confirmada |
| T07 | Gratuidade | Somente quando elegível |
| T08 | Operador desconhecido | Informar indisponibilidade |
| T09 | Horário inconsistente | Rejeitar alternativa |
| T10 | Baldeação impossível | Rejeitar alternativa |
| T11 | Provedor indisponível | Tratar erro |
| T12 | GTFS vencido | Sinalizar desatualização |
| T13 | Duplicidades | Remover duplicidades reais |
| T14 | Menos caminhada | Ordenar corretamente |
| T15 | Menor duração | Ordenar corretamente |
| T16 | Menor preço | Comparar tarifas confirmadas |
| T17 | Sem cobertura | Informar ausência |
| T18 | Somente a pé | Sem tarifa de transporte |
| T19 | Custo parcialmente conhecido | Informar custo parcial |
| T20 | Fora do calendário | Não apresentar viagem inválida |
| T21 | Regressão | Preservar funcionalidades |

Dividir em testes unitários, integração, regressão e homologação.

## 12. Roadmap
- [ ] P0 — Auditoria do repositório, arquitetura, integrações e testes.
- [ ] P0 — Implementação tarifária por operador, pagamento e perfil.
- [ ] P0 — Regras de integração e cálculo total.
- [ ] P1 — Validação de horários e etapas.
- [ ] P1 — Comparador de alternativas e interface.
- [ ] P1 — Cobertura e atualização GTFS.
- [ ] P1 — Homologação das 12 viagens com evidências.
- [ ] P1 — Testes finais, correções e documentação.

## 13. Indicadores de sucesso
| Indicador | Meta |
|---|---|
| Viagens homologadas | 12/12 |
| Tarifas fictícias | 0 |
| Trajetos fictícios | 0 |
| Inconsistências críticas de horários | 0 |
| Tarifas confirmadas com fonte rastreável | 100% |
| Testes críticos aprovados | 100% |
| Cobertura dos módulos críticos novos | >= 85% |
| Regressões | 0 |
| Classificações incorretas nos cenários testados | 0 |

## 14. Fora do escopo
Compra de passagens; recarga de cartões; rastreamento próprio de veículos; integração financeira; cobertura nacional completa; motor próprio de mapas; reconstrução integral do frontend/backend; previsão de trânsito sem fonte confiável.

## 15. Definition of Done
- [ ] Código existente auditado.
- [ ] Tarifas integradas com fontes confiáveis.
- [ ] Regras de integração tarifária implementadas.
- [ ] Perfis e pagamentos tratados corretamente.
- [ ] Horários e baldeações validados.
- [ ] Comparador funcional.
- [ ] Cobertura e atualização GTFS verificadas.
- [ ] 12 viagens reais homologadas.
- [ ] Testes unitários aprovados.
- [ ] Testes de integração aprovados.
- [ ] Testes de regressão aprovados.
- [ ] Documentação técnica atualizada.
- [ ] Pull Request revisado e CI aprovado.

## 16. Diretrizes para o agente de desenvolvimento
Atue como engenheiro responsável pela Pessoa 2. Utilize este PRD como referência principal. Analise integralmente o repositório antes de alterar código, identifique arquitetura, provedores, endpoints, motor tarifário, importador GTFS, frontend e testes. Preserve funcionalidades e reutilize código existente.

Execute as etapas do roadmap, implemente correções, rode testes unitários, de integração e regressão, corrija falhas, documente evidências reais e organize alterações em branch dedicada e Pull Request. Não se limite a diagnósticos. Avance nas tarefas desbloqueadas. Não invente tarifas, horários, trajetos, operadores ou resultados. Não use dados simulados como homologação real. Evite alterações fora do escopo e refatorações desnecessárias. Não realize merge ou deploy sem autorização explícita.

Relatório final obrigatório: funcionalidades implementadas, arquivos modificados, fontes, resultados dos testes, evidências das 12 viagens, pendências reais, critérios de aceite e instruções de execução local.

## Resultado esperado
Concluir as cinco pendências da Pessoa 2, tornando o módulo funcional, confiável, testado e demonstrável na Global Solution.

**Atualização de auditoria (07/12/2026):** consulte [auditoria-final-pessoa2.md](auditoria-final-pessoa2.md) para evidências e pendências reais. O checklist original permanece como critérios de aceite, não como declaração de conclusão.

**Nota:** este PRD foi elaborado com base nas informações fornecidas; arquitetura, fontes e cenários são propostas sujeitas à auditoria. Nenhuma nova implementação ou homologação é declarada concluída.

**Revisão consolidada:** [aceite-final-pessoa2.md](aceite-final-pessoa2.md) — evidências do commit 409e512 e critérios que permanecem pendentes. O escopo continua restrito à capital e RMSP; expansão estadual é evolução futura.
