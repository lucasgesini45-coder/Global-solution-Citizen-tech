# Aquisição GTFS — homologação Pessoa 2
07/12/2026. Escopo RMSP; nenhum feed publicado, nenhum merge/deploy.
 
## Fontes
- SPTrans: https://www.sptrans.com.br/desenvolvedores (portal remete ao login; download direto não comprovado). Cópia pública do feed da produtora catalogada pela Mobility Database: https://mobilitydatabase.org/feeds/gtfs/mdb-8. Versão arquivada de 07/12/2026: https://files.mobilitydatabase.org/mdb-8/mdb-8-202612070038/mdb-8-202612070038.zip. Catálogo declara ônibus/metrô/trem, 1.367 linhas, 22.280 pontos conforme relatório https://files.mobilitydatabase.org/mdb-8/mdb-8-202612070038/report_9.0.1.html. Relatório indica janela 01/10/2023–01/07/2027, sem calendar_dates.txt nem feed_info.txt na lista de arquivos e erro equal_shape_distance_diff_coordinates. Não equivale a ausência de erros nem a confirmação de todas as linhas. O arquivo tem frequências; horários exatos não devem ser atribuídos a serviço por frequência sem exact_times=1. Agência SPTRANS no feed não prova operadora ferroviária.
- ARTESP: https://dadosabertos.artesp.sp.gov.br/dataset/gtfs, recurso publicado como atualizado em 03/12/2026: https://dadosabertos.artesp.sp.gov.br/dataset/92e8bb31-df66-4700-ad9a-42a48f04fb7f/resource/061f18c6-e294-42ca-92ce-52d3030ee12d/download/artesp_gtfs.zip. O portal documenta interpolação de horários intermediários e ausência de exceções de feriados. Feed estadual usado apenas para conferência de linhas RMSP, sem importação/publicação estadual.
- API Trilhos ARTESP: https://ccm.artesp.sp.gov.br/metroferroviario/api/docs/; documentação indexada declara recorte da malha delegada desde 03/09/2026. Não é um ZIP GTFS completo da rede. Não foi localizada fonte GTFS separada publicada pelos operadores e verificada.
 
## Execução
Download local falhou por DNS. Workflow aquisicao-gtfs.yml executa o download real no runner, valida ZIP e inventário com utilitário existente, guarda originais e hashes em artefato, e verifica presença das linhas selecionadas e templates de serviço ativos em 07/12 e 12/12. Não exige credencial, usa cópia pública documentada em vez de contornar autenticação, não altera allowlist de produção. A validação ainda não foi executada na criação deste documento. Resultados de disponibilidade devem vir do artefato. Não afirmar homologação independente integral: o Transitous pode usar o mesmo feed de origem e o calendário não comprova operação real. Para validar embarques/desembarques, cruzar trip_id, stop_sequence, horários e frequências e registrar divergências. 

## Resultado da aquisição
Workflow 47866715720 aprovado, artefato 16082180191 com ambos ZIPs e metadados. Hashes internos conferidos localmente. Todas as linhas alvo presentes, serviços base ativos nas datas pertinentes. Consulte [cruzamento-gtfs-pessoa2.md](cruzamento-gtfs-pessoa2.md) para resultados das 12 viagens.

## Auditoria regional
[Recorte e importação isolada](auditoria-regional-gtfs-pessoa2.md): 485 linhas ARTESP identificadas pelos extremos RMSP, catálogo candidato separado, importação temporária em revalidação.
