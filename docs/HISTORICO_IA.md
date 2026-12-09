# Histórico opcional da IA — PostgreSQL

Consolidação seletiva do PR #8 sobre a main vigente. O histórico é **desativado por padrão** e independente do planejador, classificador e dados de transporte. A API /assistente/perguntar continua sem persistência.

## Consentimento e minimização

A interface solicita consentimento explícito para cada sessão de uso; não persiste a autorização. Sem consentimento não abre conexão com o banco. O histórico guarda metadados limitados e somente texto de perguntas públicas predefinidas, sem contexto anterior e com resposta de orientação local. Não guarda texto livre, GPS, endereços estruturados, geometria ou IP. Categorias de saúde/acessibilidade são omitidas. As métricas não comprovam qualidade da resposta. Os registros são pseudonimizados, não anônimos.

O servidor gera UUID aleatório antes da gravação; o navegador guarda a capacidade em sessionStorage e o app nativo apenas em memória. O banco recebe somente SHA-256 da capacidade. A capacidade permite consultar/excluir apenas a própria sessão; não a compartilhe. Não há recuperação após fechar a aba/app. Desmarcar interrompe novas gravações; excluir remove os registros mesmo quando a coleta estiver desativada. A conversa atualmente visível não é apagada ao excluir o banco. O endpoint administrativo retorna apenas agregados, exige token e não revela capacidades ou textos.

## Ativação no Render

1. Usar PostgreSQL autorizado no mesmo workspace/região; revisar custo, acesso e backup. Não criar recurso pago sem autorização.
2. No backend, configurar CHAT_HISTORY_DATABASE_URL com URL interna do banco; CHAT_HISTORY_ADMIN_TOKEN com segredo aleatório de pelo menos 32 caracteres; nunca expor em GitHub/EXPO_PUBLIC.
3. Antes de habilitar, configurar limpeza diária (job com `python -m backend.src.historico_ia`, mesma URL de banco), revisar política de privacidade e confirmar teste real. A tabela citizen_ia_historico_v2 é criada sob demanda. Não importa dados de instalações antigas. A purga também roda ao gravar/consultar; sem job diário não há garantia de remoção em períodos sem atividade. Backups e logs externos têm política própria.
4. Só então configurar CHAT_HISTORY_ENABLED=true. Desativar a flag interrompe a coleta sem apagar registros ou impedir exclusão. O banco indisponível não impede chat.
5. Testar opt-in, revogação, consulta, exclusão e isolamento. A API /agente/historico/status informa configuração, não saúde instantânea do banco. O teste CI usa PostgreSQL 16 efêmero, jamais o banco produtivo.

## Endpoints

GET /agente/historico/status; POST /agente/historico/sessao; POST /agente/historico/consultar e /apagar com JSON sessao; GET /agente/historico/admin com Authorization Bearer. A consulta de sessão retorna até 100 registros recentes. A administração só expõe agregados.

## Testes

`python -m pytest backend/tests/test_historico_ia.py -v` e `npm ci && npx tsc --noEmit` no frontend. CI PostgreSQL real com serviço isolado valida persistência, isolamento, retenção e exclusão. Não configure CITIZEN_TEST_POSTGRES_URL com banco de produção.

## Operação e falhas da retenção
O comando `python -m backend.src.historico_ia` retorna código 1 se a URL estiver ausente, a conexão falhar ou a transação não for concluída. Em caso de sucesso retorna 0 e registra apenas a quantidade removida. Configure alerta de falha do job, sem incluir segredos nos logs. As respostas bem-sucedidas de consulta, exclusão e administração usam Cache-Control: no-store. A flag de coleta permanece desativada até provisionar banco durável e confirmar a primeira execução de limpeza. A configuração do status não equivale à saúde do banco.
