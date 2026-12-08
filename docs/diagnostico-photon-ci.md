# Diagnóstico da CI de geocodificação

A execução 48108720776 renderizou MapLibre/OpenFreeMap e aprovou H12 desktop/mobile, mas recebeu HTTP 503 do Photon. A causa de transporte (DNS/TLS/timeout/rede) não estava registrada. A execução 48108720787 foi cancelada durante a instalação do Chromium no limite de 15 minutos.

- O backend registra somente provedor, categoria de falha e tentativa, sem URL/consulta ou dados de usuário.
- O E2E real repete uma vez uma falha de conexão do Photon, sem interceptar geocodificação e sem aceitar uma falha definitiva.
- A CI mantém todos os cenários e dispõe de 25 minutos; etapas de instalação do Chromium são separadas para diagnóstico.
- O endereço padrão continua sendo o serviço público de demonstração Photon. Se houver instância própria ou contratada e autorizada, configure a variável de repositório `PHOTON_API_URL` (URL base sem segredos) para a CI e a variável de ambiente homônima no backend. O padrão permanece quando vazia. Não foi criada ou contratada uma nova instância.
- Se o provedor continuar indisponível, a CI real deve falhar e o log distinguirá a causa. A seleção manual no mapa permanece disponível.
