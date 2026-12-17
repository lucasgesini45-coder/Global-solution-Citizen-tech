# Estimativas para ônibus municipais

Ao calcular uma viagem composta por ônibus identificados como SPTrans, o aplicativo apresenta os cenários Dinheiro e Bilhete Único comum. Os valores são estimativas independentes da tarifa fornecida pelo roteador. A escolha do pagamento pelo passageiro ainda não integra o ranking.

A regra consultada em 16/12/2026 está em https://www.sptrans.com.br/tarifas e em https://bilheteunico.dc.sptrans.com.br/comum/. A tabela vigente desde 06/01/2026 informa R$ 5,30 por embarque em dinheiro. O crédito comum permite até quatro ônibus diferentes em três horas por uma tarifa. Domingos, Natal, Ano Novo e aniversário da cidade têm gratuidade municipal. O cálculo usa os horários de embarque convertidos para America/Sao_Paulo.

A primeira cobertura inclui somente ônibus com agencyName SPTRANS e agencyUrl cujo domínio seja sptrans.com.br ou www.sptrans.com.br. A identificação foi observada em resposta real do Transitous para linhas 775F-31 e 6291-10. Identificadores de linha e viagem são necessários para estimar o cenário de integração. Linhas repetidas na janela não recebem estimativa de Bilhete Único. Viagens repetidas, horários ausentes, datas de embarque diferentes e operadores desconhecidos impedem a estimativa completa. A falta de tarifa não significa gratuidade.

O cenário comum pressupõe crédito comum e início de uma nova cadeia de integração. Não inclui viagens anteriores no cartão, crédito antigo ainda válido, vale-transporte, benefícios pessoais, passes de tempo ou estudante. Metrô, trem, ônibus metropolitanos e respectivas integrações estão pendentes. As regras não são atualizadas automaticamente.

O arquivo backend/data/tarifas_sptrans.json registra a fonte e a consulta. Foi escolhido 31/12/2026 como prazo operacional de revisão para evitar reutilizar a tabela após a virada de ano. Esse prazo é uma decisão do protótipo, não uma data oficial de fim da tarifa. Após o prazo, a interface volta a informar indisponibilidade até nova revisão da tabela. A consulta realizada em 16/12 não garante que não haja reajuste antecipado.

Os campos estimativa_tarifa e tarifa_centavos permanecem separados. O primeiro contém os cenários, a fonte, a versão e as condições. O segundo mantém exclusivamente a tarifa inequívoca fornecida pelo roteador. A exportação preserva ambos. A classificação por segurança e a confirmação de acessibilidade continuam independentes.

## Verificação

Testes abrangem janelas de integração, limite de quatro embarques, domingos, feriados, fuso horário, revisão vencida, dados ausentes, operadores diferentes, identificadores repetidos, preservação da entrada, integração no roteador e exportação na interface. Os casos de tarifa usam data fixa para permanecer reprodutíveis.
