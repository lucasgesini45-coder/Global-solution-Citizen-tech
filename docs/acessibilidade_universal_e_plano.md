# Acessibilidade universal do aplicativo e plano de conclusão

Data do plano original: 28/11/2026
Atualização de situação: 04/12/2026 — [entregas, pendências e prioridades](status_projeto_e_proximos_passos.md)
Branch de trabalho: raphael/seguranca-rotas
Status: requisitos e plano de implementação. Este documento não certifica conformidade nem indica que os recursos abaixo já estejam implementados.

## Objetivo do produto

Oferecer até três alternativas distintas de deslocamento, compatíveis com as necessidades obrigatórias do usuário, comparando tempo, custo e informações disponíveis sobre o percurso. Retornar menos alternativas quando não houver três viáveis. Não apresentar informação desconhecida como acessibilidade confirmada nem contagens criminais como garantia de segurança.

A acessibilidade é transversal: inclui tanto as condições físicas do trajeto quanto a capacidade de utilizar o aplicativo. “Universal” é uma diretriz de desenho inclusivo, sujeita à validação com pessoas com necessidades diferentes.

## Resumo do estado atual

Existem interface Expo/React Native, backend FastAPI, motor interno de recomendação, módulos de acessibilidade, análise experimental de registros criminais e testes. Desde o plano original, foram implementados bloqueio de rotas reais sem comprovação da necessidade sem degraus, até três alternativas distintas, busca simplificada, melhorias de teclado/foco e configuração de testes e dependências. As bases demonstrativas permanecem separadas; ainda faltam evidências físicas reais e homologação inclusiva.

Os resultados de testes relatados pela equipe não equivalem a validação de campo ou auditoria de produção. A API pública Transitous não autoriza o uso comercial pretendido nas condições consultadas; escolher fornecedor autorizado ou infraestrutura própria com dados licenciados antes de monetizar.

## Requisitos do aplicativo

Os recursos devem funcionar em conjunto, sem pressupor que idade ou deficiência determinem uma configuração. Preferências são opcionais, reversíveis e acessíveis desde a primeira tela.

| ID | Necessidade | Requisito e evidência de aceitação |
| --- | --- | --- |
| AU-01 | Cegueira e baixa visão | Elementos com nome, função e estado acessíveis; ordem de foco coerente; resultados e erros anunciados. Completar busca, comparação e seleção com VoiceOver e TalkBack sem enxergar a tela. |
| AU-02 | Baixa visão e daltonismo | Respeitar ampliação de texto do sistema; contraste adequado; informação nunca somente por cor. Testar texto ampliado sem perder botões ou conteúdo essencial. |
| AU-03 | Alternativa ao mapa | Fornecer lista navegável de etapas, embarques, desembarques, distâncias e condições conhecidas. Nenhuma operação essencial pode exigir interpretar ou tocar um mapa. |
| AU-04 | Surdez e dificuldade auditiva | Alertas em texto e sinalização visual; vibração opcional quando disponível. Conteúdo audiovisual com legendas/transcrição conforme aplicável. Executar o fluxo com áudio desligado. |
| AU-05 | Pessoas não alfabetizadas ou com pouca leitura | Orientação falada opcional, repetível e pausável; entrada por voz opcional; pictogramas acompanhados de rótulos e explicação sonora. Confirmar destino reconhecido antes de buscar. Testar compreensão com participantes reais; ícones sozinhos não comprovam compreensão. |
| AU-06 | Idosos e pouca familiaridade tecnológica | Tela inicial simples, linguagem cotidiana, uma decisão principal por etapa, botões “Voltar”, “Repetir” e “Ajuda” consistentes. Preservar dados ao voltar e orientar a recuperação de erros. |
| AU-07 | Dificuldade motora | Alvos de toque amplos e espaçados; alternativa a arrastar, pinçar ou realizar gestos precisos. Operação por teclado na web, foco visível e compatibilidade com tecnologias assistivas. |
| AU-08 | Autonomia e privacidade | Consulta básica sem cadastro, salvo impedimento operacional justificado; localização e microfone opcionais com alternativa manual. Explicar permissões de forma simples e não exigir diagnóstico ou laudo. |
| AU-09 | Necessidades combinadas | Manter voz, texto, ampliação e tecnologias assistivas utilizáveis em conjunto. Voz nunca é a única forma de entrada; áudio e vibração nunca são o único aviso. |
| AU-10 | Falha de rede e dados antigos | Exibir estado de carregamento, permitir tentar novamente e informar data/limitações dos dados. Conteúdo guardado não pode aparentar atualização em tempo real. |
| AU-11 | Preferências e previsibilidade | Configurações acessíveis, persistência opcional, possibilidade de redefinir; sem mudanças inesperadas de tela ou reprodução automática de áudio. |
| AU-12 | Ajuda acessível | Ajuda curta por etapa, em texto e áudio quando disponível. Avaliar conteúdos essenciais em Libras com pessoas surdas e profissionais qualificados; legendas não substituem Libras para todos os usuários. |

Não gravar áudio nem compartilhar preferências individuais com instituições por padrão. Se reconhecimento de voz usar serviço externo, avaliar privacidade, consentimentos/base legal aplicável, custos e retenção antes da ativação.

## Critérios de implementação e teste

- Alvo para a experiência web: WCAG 2.2 nível AA; no aplicativo nativo, aplicar os princípios pertinentes e validar as APIs de acessibilidade de cada plataforma. Não anunciar conformidade antes da avaliação completa.
- Adotar como meta de produto áreas de toque de pelo menos 48 × 48 unidades lógicas nas interfaces nativas e 48 × 48 CSS px na web; verificar espaçamento e tamanho efetivo em dispositivos reais. Esta meta de usabilidade não é uma transcrição do mínimo normativo WCAG.
- Usar componentes compartilhados acessíveis para botões, campos, alertas, cartões de rota e modais.
- Cobrir automaticamente nomes/estados dos controles, foco e estados de erro quando possível; complementar com inspeção manual, teclado, leitores de tela e texto ampliado.
- Validar com pessoas com deficiência visual e auditiva, idosos, pessoas não alfabetizadas e com pouca familiaridade tecnológica, incluindo necessidades combinadas.
- Tarefas de aceitação: informar destino, corrigir reconhecimento errado, escolher necessidades, entender alternativas, selecionar rota, voltar, pedir ajuda e recuperar falha de conexão.
- Registrar dispositivo, tecnologia assistiva, versão, tarefa, dificuldade, severidade e correção. Não coletar diagnóstico desnecessário.
- Bloquear o piloto público enquanto houver barreiras críticas no fluxo essencial. Testes automatizados sozinhos não comprovam acessibilidade universal.

## Próximos passos priorizados

1. Consolidar as branches, dependências e CI, incluindo arquivos test_*.py e teste_*.py.
2. Unificar o fluxo real com o motor de recomendação e a validação das necessidades; custo desconhecido não confirma orçamento e acessibilidade desconhecida não confirma compatibilidade.
3. Escolher provedor comercialmente autorizado; preservar geometria real, identificadores, fontes e validade dos dados.
4. Implementar AU-01 a AU-11 no fluxo essencial, com avaliação de AU-12 junto aos participantes. Acessibilidade deve ser construída antes do piloto, não acrescentada somente no final.
5. Verificar em campo percursos limitados em São Paulo e executar testes de uso inclusivos.
6. Fazer piloto com dois ou três parceiros e 50–100 usuários, medindo tarefas concluídas, barreiras encontradas, uso recorrente, cobertura, atualidade e disposição de pagamento.
7. Escalar por cidade após validar fontes locais, operação, suporte, desempenho e custo por consulta.

## Viabilidade e operação

Priorizar hipótese B2B2C: hospitais, universidades ou empresas contratam o serviço para seus públicos. Validar dois pilotos pagos antes de ampliar o investimento. Não vender rastreamento individual nem permitir que anúncios determinem o ranking.

Orçar separadamente desenvolvimento, fornecedores, infraestrutura, verificação de acessibilidade, suporte e manutenção. As faixas financeiras discutidas na revisão são estimativas para planejamento, não cotações ou promessa de lucro.

Antes de lançamento comercial: acordo entre autores, licenças e atribuições, avaliação LGPD, política de retenção, contratos, revisão das mensagens ao consumidor e enquadramento contábil. A análise criminal permanece experimental até validação metodológica e de qualidade das fontes. Consulta diária não significa atualização diária da fonte.

## Referências

- WCAG 2.2: https://www.w3.org/TR/WCAG22/
- Condições da API pública Transitous: https://transitous.org/api/
- LGPD: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm
- Lei Brasileira de Inclusão: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2015/lei/l13146.htm

## Registro de elaboração

Requisitos organizados com auxílio de IA a pedido de Raphael. A equipe deve validar implementação, custos, fontes e usabilidade com participantes antes de declarar qualquer recurso pronto. Alteração exclusivamente documental; nenhum comportamento do aplicativo foi modificado por este registro.
