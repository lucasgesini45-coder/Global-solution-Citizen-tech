# Monitoramento gratuito de produção

O workflow `.github/workflows/monitoramento-producao.yml` executa o smoke test com Python padrão, sem dependências adicionais ou contratação de infraestrutura. Usa o runner hospedado padrão do GitHub para este repositório público, sujeito às políticas e disponibilidade do GitHub Actions.

- Frequência: diariamente às 12h17 UTC (09h17 de Brasília), após o workflow estar na branch padrão; também admite execução manual. Agendamento pode sofrer atraso ou ser desativado pelo GitHub em repositórios públicos inativos.
- A execução de pré-validação é disparada exclusivamente pelo push em `qa/monitoramento-gratuito`.
- Não é keep-alive, não promete disponibilidade contínua e não substitui monitoramento de baixa latência. Uma consulta diária respeita o plano atual e reduz carga externa.
- O teste verifica saúde, HTML/bundles, contratos, estado do histórico, chat sem consentimento, bloqueio de acessibilidade, geocodificação e rota pública real, além da validação de entrada dos horários.
- Não grava conversas nem usa credenciais. Não afirma que o histórico está ativo ou que tarifas, horários reais e acessibilidade física possuem cobertura integral.
- O resumo diferencia falha de teste de contingência de geocodificação e tarifa não confirmada. A falha fica visível no Actions; notificações dependem das preferências de conta/repositório. Nenhum canal externo de alerta foi configurado.
- O artefato JSON é retido por sete dias. O primeiro acesso pode ter latência maior devido à inicialização do serviço gratuito.

Execução manual: `CITIZEN_PRODUCTION_URL=https://citizen-tech-mobilidade.onrender.com python scripts/smoke_producao.py`.

Em falha: confira os logs do workflow, os deploys e os logs do Render. Se a falha for externa, não invente dados ou preços nem altere a aplicação para mascarar indisponibilidade. Reexecute manualmente depois de diagnosticar. Não é necessário banco ou serviço pago.

## Inicialização a frio
A primeira consulta `/health` tem até oito tentativas (timeout de 15 s por consulta, intervalo de 10 s; duração nominal máxima de 190 s). Somente 502/503/504 e falhas transitórias de conexão são repetidos. Erro de contrato, certificado ou HTTP definitivo falha imediatamente. Uma recuperação registra as tentativas e a duração; não afirma a causa exata. Se a saúde falhar definitivamente, os oito cenários dependentes são marcados SKIP e o workflow falha. Após a saúde, os demais cenários mantêm suas verificações originais e não repetem indiscriminadamente as consultas. Os testes unitários do monitoramento não utilizam rede.
