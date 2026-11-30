# Percurso sem degraus no fluxo real

## Comportamento desta etapa

O endpoint `POST /rotas/reais` não recomenda trajetos quando
`evitar_escadas=true`, pois os adaptadores reais ainda não estão conectados
a uma fonte verificada de acessibilidade para todo o percurso.

A resposta é HTTP 409, com `detail` em linguagem simples e cabeçalho
`X-Codigo-Erro: acessibilidade_nao_confirmada`. Não inclui geometria de rota.
A validação acontece antes de consultar Transitous ou o fallback ORS;
ter uma chave ORS configurada não remove a restrição.

Sem a exigência, a consulta continua funcionando e mantém a acessibilidade
como `NAO_VERIFICADA`. Isso não transforma o resultado em rota acessível.

O chat apresenta a mesma limitação com `rota=null` e não sugere retirar
a necessidade. A interface limpa o resultado ao alterar preferências e
ignora respostas de consultas feitas com preferências anteriores, inclusive
se uma opção for ligada e desligada enquanto a consulta estiver em andamento.

## O que ainda falta

Este bloqueio corrige a recomendação sem comprovação; não integra uma base
real, não comprova a inexistência de caminhos acessíveis e não conclui a
acessibilidade universal da interface.

Para liberar uma alternativa compatível no futuro, será necessário obter
identificadores e geometria completos, associar todos os trechos a registros
verificados e atuais e aplicar o avaliador às alternativas antes da seleção.
Nenhum campo enviado pelo cliente poderá servir como autodeclaração dessa
compatibilidade. Dados simulados não deverão liberar trajetos reais.

## Validação

- Testes HTTP para os quatro modais, com e sem chave ORS.
- Testes de preservação do fluxo sem exigência e do aviso de não verificação.
- Teste de tentativa de confirmação enviada pelo cliente.
- Testes do chat passando pelo bloqueio real, sem chamadas externas.
- Compilação de tipos do frontend: `npx tsc --noEmit`.

Verificação manual pendente em dispositivo real:

1. Buscar uma rota sem a opção e confirmar o aviso de não verificação.
2. Marcar “Preciso de percurso sem escadas”: a rota anterior deve desaparecer.
3. Consultar novamente: deve aparecer a mensagem de acessibilidade não
   confirmada, sem trajeto recomendado.
4. Repetir pelo chat: a necessidade deve ser mantida, sem proposta de removê-la.
5. Alterar a opção enquanto uma consulta estiver carregando: sua resposta
   antiga não deve voltar a preencher o mapa.
6. Conferir anúncio da mensagem e estado da opção com VoiceOver/TalkBack.
