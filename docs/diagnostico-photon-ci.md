# Diagnóstico da CI de geocodificação

A execução 48108720776 renderizou MapLibre/OpenFreeMap e aprovou H12 desktop/mobile, mas recebeu HTTP 503 do Photon. A causa de transporte (DNS/TLS/timeout/rede) não estava registrada. A execução 48108720787 foi cancelada durante a instalação do Chromium no limite de 15 minutos.

- O backend registra somente provedor, categoria de falha e tentativa, sem URL/consulta ou dados de usuário.
- O E2E real repete uma vez uma falha de conexão do Photon, sem interceptar geocodificação e sem aceitar uma falha definitiva.
- A CI mantém todos os cenários e dispõe de 25 minutos; etapas de instalação do Chromium são separadas para diagnóstico.
- O endereço padrão continua sendo o serviço público de demonstração Photon. Se houver instância própria ou contratada e autorizada, configure a variável de repositório `PHOTON_API_URL` (URL base sem segredos) para a CI e a variável de ambiente homônima no backend. O padrão permanece quando vazia. Não foi criada ou contratada uma nova instância.
- Se o provedor continuar indisponível, a CI real deve falhar e o log distinguirá a causa. A seleção manual no mapa permanece disponível.

## Contingência de 08/12/2026

O diagnóstico confirmou oito timeouts. Foi adicionado um segundo endpoint Photon compatível **opcional**, `PHOTON_FALLBACK_URL`, configurável apenas pelo operador e usado somente em falhas transitórias. Não configurar uma instância não autorizada; não usar Nominatim público para autocomplete. Nenhum endpoint secundário foi contratado ou ativado.

O catálogo local contém 20 pontos públicos da homologação anterior, extraídos do artefato 16062429633 (SHA-256 cb8a0578c2c7f99feed73c42849af7da8c9554285ac49fd656576fbda42244fa). São coordenadas de referência registradas em 07/12/2026, não validação física ou catálogo completo. Correspondência exata de nome/município; não serve para endereços residenciais, números ou outros locais desconhecidos. Retorna a fonte original, data e modo explícito. A UI avisa sobre a contingência e pede confirmação no mapa. Cache de contingência tem validade curta. Não se usa esse catálogo para inventar rotas, tarifas ou geometria.

O teste real registra separadamente o modo de geocodificação utilizado e mantém as asserções de Transitous, alternativas, renderização e layout. Uma execução aprovada com catálogo prova a operação degradada da aplicação, **não** comprova a disponibilidade ao vivo do Photon. O log continua mostrando a falha externa. A proteção de privacidade foi corrigida no teste para avaliar a mensagem do registro, não o nome do logger.
