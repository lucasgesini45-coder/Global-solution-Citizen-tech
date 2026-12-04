# RotaViva / Citizen Tech — situação e próximos passos
**Atualizado em 04/12/2026 · Resumo para a equipe**

**Versão conferida:** branch `raphael/seguranca-rotas`, commit `3adb8b7`. Este retrato não significa que essas entregas já estejam na `main`. Integração final depende de revisão do grupo.

## Resumo para compartilhar

Temos um protótipo funcional de planejamento de deslocamentos em São Paulo, com busca de ruas e estabelecimentos, mapa, até três percursos reais e preferências de mobilidade. A busca já encontra “Rua Mairinque, Vila Mariana” digitando apenas “Mairinque”. Há módulos testados de acessibilidade, processamento experimental de registros criminais, banco, importação de transporte e assistente cidadão.

Ainda não temos três rotas comprovadamente mais seguras, mais baratas e mais rápidas. Os percursos dependem da cobertura do provedor; preços podem faltar; não há fonte real de acessibilidade conectada para todos os trechos nem pontuação criminal validada. O aplicativo também precisa de homologação com leitores de tela, pessoas idosas, pessoas com pouca leitura e outras necessidades antes do piloto.

**Prioridade:** fechar o fluxo completo com dados confiáveis e uso simples antes de ampliar recursos ou lançar comercialmente.

## Complemento: diagnóstico da frente de Raphael — 04/12/2026

Foi implementado um relatório por trecho que conecta identificação exata, associação, validade e avaliação de passagem sem degraus. Indica fonte, datas, motivo e ação sugerida para cada pendência. A demonstração é inteiramente simulada e não libera recomendações reais.

Validação desta etapa: **367 testes e 30 subtestes do backend aprovados**. A interface não foi alterada nem retestada nesta etapa. [Como executar e interpretar o relatório](cobertura_acessibilidade.md).

Continua faltando coletar/revisar evidências físicas reais e conectá-las ao fluxo de rotas reais. O relatório facilita identificar essas pendências; não representa conclusão dessa integração operacional.

## 1. O que já está implementado

“Implementado” indica código disponível e evidência de funcionamento; não equivale a produto homologado para uso público.

| Frente | Entrega disponível | Limite atual |
| --- | --- | --- |
| Aplicativo e API | Frontend Expo/React Native/TypeScript e backend FastAPI; execução local | Servidores precisam estar ativos; não comprova implantação pública ou publicação em lojas |
| Busca de endereços | Photon/OpenStreetMap; ruas, estabelecimentos, GPS autorizado e seleção no mapa | Cobertura depende da fonte; não há garantia para todos os nomes ou erros de digitação |
| Busca simples | Contexto de São Paulo, complemento de logradouro, deduplicação e bairros/cidades nas sugestões | Prioridade padrão da capital, sem personalização automática pela posição da pessoa |
| Número do imóvel | Campo opcional em origem e destino; indicação de número não confirmado | A fonte não confirmou a porta 125 da Rua Mairinque na consulta realizada |
| Mapa e trajetos | Percursos e etapas de caminhada, ônibus e metrô/trem conforme geometria do provedor | Trechos e horários podem faltar; não é navegação curva a curva homologada |
| Alternativas | Até três percursos distintos; escolha atualiza mapa e etapas | Pode haver menos de três; não são classificados como “mais seguros” |
| Preferências | Menos caminhada influencia a seleção; resposta antiga é descartada após mudança de preferência | Ainda falta ampliar e validar necessidades e limites configuráveis |
| Proteção de acessibilidade | Exigir percurso sem escadas bloqueia a recomendação real quando não há comprovação | O bloqueio protege contra uma recomendação indevida, mas ainda não entrega uma rota acessível verificada |
| Acessibilidade física | Validação de dados, barreiras, validade, associações e adaptadores com testes | Base demonstrativa/simulada; não comprova rampas, calçadas, elevadores ou acessos reais |
| Interface acessível | Rótulos, estados de controles, foco visível, teclado e instruções textuais de etapas | Homologação manual, leitores de tela e acessibilidade universal ainda pendentes |
| Tarifas | Motor acadêmico separado; consulta e leitura conservadora de tarifas MOTIS | Consulta real testada não trouxe preços; valor ausente continua desconhecido |
| Segurança criminal | Inspeção Excel, janela temporal, qualidade geográfica, agrupamento, pendências e proximidade por rota | Experimental; não mede risco individual nem determina a rota mais segura |
| Assistente | Chat integrado e conteúdo/classificação acadêmicos | Precisa de curadoria contínua, revisão de referências e validação de compreensão |
| Infraestrutura | SQLite, migrações, importador GTFS e configuração de testes/CI | Existência dos módulos não significa feed real atualizado, operação contínua ou produção homologada |

## 2. Evidências de validação

| Verificação | Resultado registrado | Alcance |
| --- | --- | --- |
| Backend completo, etapa de alternativas e número | 340 testes e 22 subtestes aprovados | Execução anterior à última melhoria de busca; aviso conhecido de depreciação Starlette/httpx |
| Interface nessa mesma etapa | 20 testes aprovados e TypeScript sem erros | Chromium, desktop e celular web; API e renderizador do mapa simulados |
| Alteração de busca simplificada | 44 testes relacionados aprovados | Não é uma nova execução da suíte completa |
| Consulta real de rotas | Três percursos retornados | Sem tarifas nessa consulta; não comprova cobertura de todas as viagens |
| Consulta real por “Mairinque” | Rua Mairinque, Vila Mariana, São Paulo em primeiro lugar | Homônimo do Mandaqui também preservado |
| Testes do usuário no Mac | Fluxos executados e problemas reportados/corrigidos durante desenvolvimento | Não substituem homologação formal em Safari, iOS e Android |

Não somar contagens de execuções diferentes. Teste automatizado não comprova segurança física, atualização da fonte ou acessibilidade em campo.

## 3. O que falta — ordem de execução

### Prioridade 1: concluir o fluxo essencial

- [ ] **Consolidar a entrega do grupo:** revisar esta branch, abrir/atualizar PR conforme o fluxo da equipe, conferir conflitos e executar a suíte completa na versão integrada. Concluído quando a versão escolhida para entrega reproduzir os testes e a demonstração.
- [ ] **Homologar busca simples:** ruas sem prefixo, nomes de hospitais, abreviações, homônimos, número e bairro; testar erros de digitação. Não selecionar silenciosamente um local ambíguo. Concluído quando participantes encontrarem e confirmarem o destino sem ajuda.
- [ ] **Resolver a cobertura de tarifas:** fonte por operador, vigência, perfil, pagamento e integração; comparar com valores verificados. Concluído quando o app apresentar valor e condições ou explicar exatamente o que não pôde calcular.
- [ ] **Verificar pelo menos 12 viagens reais:** caminhada, ônibus, metrô/trem, baldeações e trajetos sem resultados. Conferir mapa, embarque, desembarque, distância e tempo. Registrar data, fonte e divergências.
- [ ] **Comparar alternativas de forma clara:** destacar tempo, caminhada, baldeações e preço quando conhecido, sem transformar dado ausente em vantagem. Informar por que há menos de três alternativas.
- [ ] **Retestar após integração:** backend, TypeScript, interface, permissões negadas, rede lenta, falha do provedor, endereços trocados e solicitações repetidas.

### Prioridade 2: acessibilidade real e universal

- [ ] **Fonte física por trecho:** calçadas, rampas, degraus, elevadores, acessos e pontos de embarque, com origem, data, validade e tratamento de dados vencidos.
- [ ] **Conectar evidências ao fluxo real:** não usar a base simulada como prova de acessibilidade; manter bloqueio de necessidades obrigatórias sem confirmação.
- [ ] **Deficiência visual:** testar VoiceOver/TalkBack, ordem do foco, anúncios de erros/resultados, ampliação, contraste e alternativa textual ao mapa.
- [ ] **Dificuldade auditiva:** concluir fluxo sem áudio; avisos visuais/textuais, legendas quando houver conteúdo audiovisual e vibração opcional conforme plataforma.
- [ ] **Pouca leitura ou analfabetismo:** entrada por voz e leitura falada opcionais, confirmação do destino reconhecido, repetição das instruções e pictogramas compreensíveis. Voz ainda não é uma funcionalidade própria homologada do aplicativo.
- [ ] **Idosos e pouca familiaridade tecnológica:** linguagem simples, etapas curtas, ajuda contextual, botões claros, recuperação de erros e preservação do que já foi preenchido.
- [ ] **Dificuldade motora:** revisar tamanho e espaçamento dos controles e eliminar dependência de gestos precisos.
- [ ] **Testes com pessoas:** incluir necessidades combinadas; registrar dificuldades, corrigir barreiras críticas e repetir as tarefas. O termo “universal” continua sendo objetivo, não certificação.

### Prioridade 3: segurança criminal e atualização

- [ ] Confirmar referência espacial, qualidade e possibilidade de uso das fontes criminais.
- [ ] Definir tratamento de subnotificação, diferenças entre locais, duplicidades, crimes relevantes e exposição ao deslocamento; validar metodologia antes de ordenar rotas por segurança.
- [ ] Definir limite operacional de defasagem e indicar data/cobertura da base na consulta.
- [ ] Implementar atualização programada com rastreabilidade, validação, alertas de falha e recuperação.
- [ ] Distinguir “consulta diária” de “fonte atualizada diariamente”. Criminalidade em tempo real não está entregue.
- [ ] Não usar ausência de registros próximos como ausência de risco nem contagens brutas como pontuação de segurança.

### Prioridade 4: piloto, operação e viabilidade

- [ ] Implantar ambiente de homologação com HTTPS, configuração documentada, monitoramento, backups e restauração testada.
- [ ] Rever licenças, atribuições e condições dos provedores para o uso pretendido; não presumir que serviços públicos de demonstração sustentem operação comercial.
- [ ] Revisar privacidade, permissões de localização/microfone, retenção e exclusão de dados; obter avaliação jurídica e contábil antes do lançamento. Este documento não é parecer legal.
- [ ] Estimar custo por consulta e usuário ativo: busca, mapas, rotas, voz, infraestrutura, suporte e validação de campo. Ainda não há orçamento operacional ou lucratividade demonstrada.
- [ ] Validar uma hipótese de receita com parceiros, por exemplo hospitais, universidades e empresas. Considerar piloto pago após homologação; modelo comercial e preços ainda são decisões da equipe.
- [ ] Expandir por região somente após confirmar cobertura, capacidade, qualidade e custo de atendimento.

## 4. Divisão sugerida entre cinco frentes

Atribuição proposta; os nomes e prazos devem ser acordados pelo grupo.

| Frente | Responsabilidade seguinte | Entrega verificável |
| --- | --- | --- |
| Interface e experiência inclusiva | Busca simples, comparação e acessibilidade da interface | Fluxo testado com usuários e registro de correções |
| Transporte e tarifas | Percursos, feeds, horários, operadores e custos | Matriz de viagens reais e regras tarifárias verificadas |
| Acessibilidade e segurança — frente de Raphael | Evidências por trecho, validade e análise criminal | Contratos das fontes, critérios de bloqueio e relatório de limitações |
| Backend e operação | Integrações, dados, atualização, logs e homologação | Ambiente reproduzível, monitorado e com recuperação testada |
| Qualidade, conteúdo e produto | Testes integrados, curadoria, documentação e parceiros | Checklist de aceite, demonstração e plano de piloto |

## 5. O que já podemos demonstrar — e o que ainda não prometer

**Podemos demonstrar:** busca simples, seleção de rua/estabelecimento, mapa, alternativas quando fornecidas, etapas, preferência por menos caminhada, bloqueio sem comprovação de acesso e laboratório acadêmico identificado.

**Ainda não prometer:** três rotas sempre disponíveis; menor preço garantido; “rota segura”; ausência de barreiras; elevadores funcionando; criminalidade em tempo real; localização exata de toda porta; acessibilidade universal certificada; atualização diária já operacional.

**Critério para o piloto:** fluxo essencial confiável, fontes e limitações compreensíveis, ausência de barreiras críticas de uso, suporte preparado e testes reais registrados.

## Documentação de apoio

- [Plano de execução](PLANO_EXECUCAO_PRD.md)
- [Acessibilidade universal](acessibilidade_universal_e_plano.md)
- [Teclado e VoiceOver — roteiro manual pendente](validacao_teclado_voiceover.md)
- [Rotas, números e tarifas](rotas_reais_enderecos_tarifas.md)
- [Execução dos testes](executar_testes.md)
- [Registro de uso de IA e validações](uso_ia.md)

O relatório de importação SPTrans existente registra um **arquivo de teste com validade expirada**. Não deve ser apresentado como evidência de uma base operacional atualizada.

Documento elaborado com auxílio de IA, conferindo os arquivos da branch e os resultados registrados nesta sessão. Nesta atualização não foram executados novos testes nem alterado o comportamento do aplicativo.


## Complemento: preparação da coleta — 04/12/2026

Disponíveis formulário local vazio e triagem de evidências com campos pendentes, datas e conflitos entre fontes. Registros completos permanecem PENDENTE_REVISAO e nunca autorizam uma rota real. A criação usa Downloads e não sobrescreve arquivos. [Guia de coleta](coleta_evidencias_acessibilidade.md).

Última validação desta etapa: 389 testes e 30 subtestes do backend aprovados. Nenhuma nova validação de interface ou coleta física realizada. Revisão humana rastreável, vinculação ao trecho e integração operacional continuam pendentes.
