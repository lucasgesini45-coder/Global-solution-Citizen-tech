# Etapa 5 — Consolidação seletiva do PR #9

Base main: 06e0782cf423e19a4493c646b0ccefc015d5b39c. Origem: fdc6c2c4bb0ecbef6414309cf43872e7e2b54d8b. Não substitui o planejador, histórico PostgreSQL, tarifas ARTESP, Transitous, cache Photon ou contingência de endereços.

## Entregas
- Módulos de auditoria temporal, validação da base, coordenadas, distância, proximidade e análise experimental. Scripts e limite municipal IBGE com metadados originais. A planilha criminal não integra o commit; relatórios locais não devem ser publicados.
- Módulos de coleta, validade, associação exata e cobertura da passagem sem degraus; base simulada e formulários pendentes somente para laboratório. Testes originais e registro de pytest para arquivos teste_*.py.
- Requisito obrigatório sem escadas: HTTP 409 antes de qualquer consulta de roteamento, sem geometria e sem fallback ORS. Chat informa ausência de confirmação; não sugere remover a necessidade. Motor local descarta alternativas desconhecidas e incompatíveis quando a necessidade é exigida.
- Foco visível no planejador, estado da opção, alerta acessível e testes Chromium com teclado, erro e ausência de rota indevida. Mantém invalidação de consultas desatualizadas e GPS.
- Sem exigência de acessibilidade, rotas reais e tarifas preservadas.

## Limites
Não há fonte operacional de acessibilidade por trecho, elevadores ao vivo ou evidência física. Não há pontuação criminal, classificação de risco ou rota mais segura. A base simulada e análise experimental não são usadas pela API real. Dados criminais exigem fonte autorizada, deduplicação, referência espacial, cobertura temporal e metodologia validadas antes de qualquer uso operacional. Não foi realizada coleta em campo. Testes de leitor de tela e dispositivos físicos continuam pendentes.

## Operação local
Instalar backend/requirements.txt. Executar `python -m pytest backend/tests -v`; validar malha com `python validar_limite_municipal.py`; gerar formulário com `python preparar_coleta_acessibilidade.py`. A inspeção da planilha é local e não deve receber dados pessoais em repositório público. O PR antigo contém melhorias de busca por número/logradouro e tarifas antigas não importadas nesta etapa; precisam revisão independente para preservar a contingência e o motor atual.

## Correção de teclado
A tentativa de sintetizar clique após Espaço não passou na CI. A versão web dos nove controles de seleção (checkbox e tab) agora usa um botão HTML com papel ARIA, estado acessível, disabled e foco visível. Android/iOS mantêm Pressable. O E2E verifica o elemento real, Espaço, Enter, repetição, clique, alerta e ausência de rota indevida. Não confundir Chromium mobile com homologação em dispositivo físico.

## Conversão segura de estilos web
O controle HTML recebe somente as propriedades CSS explícitas utilizadas pelos nove controles atuais. Dimensões são normalizadas para número finito ou string; valores animados e símbolos são descartados. Não há cast amplo de ViewStyle para CSSProperties. Pré-validação isolada deve passar em TypeScript, export Expo, backend, PostgreSQL e Chromium desktop/mobile, incluindo foco, repetição de tecla, perda de foco, estado desabilitado e mudança de abas.
