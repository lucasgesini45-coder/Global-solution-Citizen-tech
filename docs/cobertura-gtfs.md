# Diagnóstico de cobertura GTFS — Pessoa 2

GET /api/transport/coverage?data=2026-12-07 e GET /api/transport/data-status retornam o diagnóstico do banco local configurado por CITIZEN_DB. A data é o dia de serviço GTFS, não a data civil de cada passagem após meia-noite. Sem data, usa America/Sao_Paulo.

Estados por sistema: disponível, parcial, desatualizada, indisponível. Inventário, operadores, vigência, SHA-256, importação e calendário (incluindo exceções) são consultados sem escrever no banco. Feed de teste/histórico não comprova cobertura real. A política local inicial de revisão é 30 dias desde a importação; não comprova atualização do fornecedor. Municípios, tarifas GTFS e última atualização na origem são nulos enquanto não houver dados persistidos. A cobertura do Transitous permanece não verificada, pois seus feeds são independentes. A disponibilidade de serviços programados não comprova uma viagem origem-destino nem operação em tempo real.

Validação de horários aceita horas acima de 24, mas rejeita minutos/segundos fora da faixa e horas negativas. Frequências inválidas são rejeitadas antes da expansão. Não há download periódico automático de GTFS nesta entrega.

Execução: python -m pytest backend/tests/transporte -v. Para verificar dados reais, importar arquivos oficiais pelo importador existente, com origem_dados real, e consultar os endpoints. Não usar fixtures como evidência de homologação.
