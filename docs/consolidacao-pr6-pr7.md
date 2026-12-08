# Consolidação dos PRs #6 e #7 — 08/12/2026

Base: `765dceb5b7320d5f2e6993c78a715914f4a6f096` (311 testes aprovados). Integração seletiva, sem merge dos heads antigos.

- #6: preservados núcleo cidadão, terminal, casos A/B, documentos, tela inicial, horários e planejador. Atualizadas as 15 intenções existentes sem alterar as frases de treino, limiar, número de intenções ou a base institucional. Restaurados testes de previsão, relatórios e integração IA.
- #7: mantido um orquestrador (`agente_api.py`), sem copiar `conversa_local.py` (que devolvia o primeiro registro por tema). Aproveitados saudações, agradecimento e continuidades explícitas; perguntas ambíguas não recebem respostas por tema arbitrário.
- Testes de viagem/economia antigos não foram copiados literalmente: dependiam de `etapas_completas` e estimativas legadas. A main usa `_etapas`, `calcular_tarifa_real` e os testes de cronologia, tarifas e alternativas da Pessoa 2. Nenhum motor de tarifas foi substituído.
- O histórico PostgreSQL (#8) e a segurança/acessibilidade (#9) não fazem parte desta etapa. Não foram alteradas as bases oficiais ou suas datas de verificação. A base de FAQ não implica revisão humana das fontes.
- A confirmação final depende da CI do candidato. As branches antigas permanecem preservadas.
