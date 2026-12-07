# Atualização automática — Pessoa 2

Rotina diária às 04:23 BRT (07:23 UTC) no GitHub Actions após merge na branch padrão. Nesta branch, workflow por PR valida as fontes e gera artefatos; não altera produção. Comandos: `python -m backend.src.transporte.atualizacao` e, no ambiente autorizado com volume persistente, `python -m backend.src.transporte.atualizacao --aplicar-gtfs`.

Fontes oficiais:
- https://dadosabertos.artesp.sp.gov.br/en/dataset/gtfs — CKAN seleciona ZIP mais recente pela data do recurso; portal informa atualização de 03/12/2026, abrangência estadual metropolitana, horários interpolados e ausência de feriados. O ZIP estadual é auditado, não importado automaticamente no recorte RMSP.
- https://www.sptrans.com.br/tarifas — extrai tabela vigente com 10 valores exatos, compara catálogo existente e registra candidato. Mudanças exigem revisão das regras, datas e condições; não sobrescreve catálogo tarifário ativo.
- https://www.sptrans.com.br/desenvolvedores — acesso ao GTFS mediante área de desenvolvedor. Configurar CITIZEN_GTFS_SPTRANS_URL, CITIZEN_GTFS_METROFERROVIARIO_URL ou CITIZEN_GTFS_EMTU_URL apenas para ZIP regional oficial verificado. Não usar credenciais em URL; fontes autenticadas ainda requerem adaptador autorizado.

Segurança: HTTPS e hosts oficiais inclusive redirecionamentos, limites de tamanho, validação estrutural de ZIP, SHA-256, recusa de feed vazio/vencido, regressão de inventário superior a 20% ou redução de vigência; troca atômica no SQLite. Política inicial de 20% é limiar operacional, não regra GTFS. O importador existente também aplica seu recorte de SP. A rotina local só aplica feeds configurados com --aplicar-gtfs. Agendamento do Actions não atualiza disco Render; configurar execução no ambiente persistente após autorização. Catálogo tarifário candidato ARTESP vem de fare_attributes/fare_rules, sem inferência de seção, região, descontos ou TOP. Não estende vigência de catálogos ativos só por baixar dados. Falhas ficam no resumo e retornam exit 1; os artefatos são preservados para revisão.

Testes: python -m pytest backend/tests/transporte/test_atualizacao.py -v. Atualização de regras especiais/TDI e promoção automática de tarifas ainda não implementadas, por falta de fonte estruturada suficiente. O roteador Transitous mantém seu próprio ciclo de importação.
