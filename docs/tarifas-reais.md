# Catálogo tarifário inicial — Pessoa 2

Fonte oficial: https://www.sptrans.com.br/tarifas — consultada em 07/12/2026, valores vigentes desde 06/01/2026. Revisão operacional até 31/12/2026 (não é vencimento oficial). Valores em centavos.

Escopo: SPTrans e operadores ferroviários identificados explicitamente; crédito eletrônico comum, VT, estudante elegível e dinheiro municipal. Integrações conservadoras dentro das janelas publicadas. Pressupõe créditos vigentes, início de nova cadeia tarifária e elegibilidade declarada pelo passageiro, não comprovada pelo aplicativo. Não calcula madrugador, integrações ferroviárias com área paga desconhecida, combinações não suportadas ou ônibus metropolitanos. Identificadores reais de agência precisam ser homologados com o Transitous. Sem correspondência, retorna indisponível. Não há atualização automática de preços nesta entrega.

API POST /rotas/reais aceita pagamento (dinheiro ou bilhete_unico), perfil_tarifario (comum, vale_transporte, estudante) e elegibilidade_declarada. Sem pagamento informado, não presume tarifa. Campo tarifa_centavos continua compatível; tarifa contém status e fonte. Frontend ainda não envia as preferências.
