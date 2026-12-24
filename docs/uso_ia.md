# Registro de Uso de Ferramentas de Inteligência Artificial - Evolução v2

| Ferramenta/modelo | Data | Responsável | Finalidade | Resumo do pedido | Saída aproveitada | Alterações humanas | Fontes conferidas | Testes realizados | Limitações |
|---|---|---|---|---|---|---|---|---|---|
| Antigravity (Gemini 3.8 Flash) | 15/11/2026 | PENDENTE | Etapa E0: Reconhecimento, sem código novo | Ler repositório, branch evolucao-v2, conferir tarifas e GTFS, criar docs | Mapeamento de testes iniciais, fontes reais e registro de dúvidas | PENDENTE | Seções 7.1, 9.2 e 15 da especificação | `python -m pytest backend/tests`: 61 passed; `cd "global solution part2 - tarifas"; python -m pytest`: 78 passed | GTFS real SPTrans não fornecido na pasta local; sem GTFS público direto para Metrô/EMTU |
| Antigravity (Gemini 3.8 Flash) | 15/11/2026 | PENDENTE | Etapa E1: Consolidar pacotes sem mudar comportamento | Mover part2/src para backend/src/rotas, fixtures e testes; remover sys.path; constantes 13.1; atualizar demo e CI | Pacotes consolidados, imports relativos e módulo autônomo backend/src/rotas | PENDENTE | Seções 4, 13.1, 14 e 15 (E1) da especificação | `python -m pytest backend/tests`: 139 passed; `python -m backend.src.rotas.exemplos.demo`: 3 rotas exibidas | Código e testes movidos mantendo comportamento anterior idêntico |
| Antigravity (Gemini 3.8 Flash) | 15/11/2026 | PENDENTE | Etapa E2: Banco SQL único | Implementar backend/src/db/, config_app.py, 6 migrações, documentar, purgar e apagar_tudo | Banco SQLite único com migrações numeradas, retenção LGPD e documentação | PENDENTE | Seções 6, 13.2, 14 e 15 (E2) da especificação | `python -m pytest backend/tests/db/test_banco.py`: 10 passed; `python -m pytest backend/tests`: 149 passed; `python -m backend.src.db.documentar`: gerado docs/esquema_banco.md | Esquema estruturado e purga implementados conforme requisitos DB-01 a DB-13 |
| Antigravity (Gemini 3.8 Flash) | 15/11/2026 | PENDENTE | Etapa E3: Importador GTFS e fixtures | Implementar importar_gtfs.py, validacao.py, fixture gtfs_mini e testes T-GT01 a T-GT13 | Importador de GTFS em fluxo sem descompactar em disco, troca atômica, padrões de viagem e relatório | PENDENTE | Seções 7, 13.1, 14 e 15 (E3) da especificação | `python -m pytest backend/tests/transporte/test_importar_gtfs.py`: 13 passed; `python -m pytest backend/tests`: 162 passed | GTFS real SPTrans aguardando download pela equipe (cadastro exigido); testes e pipeline usam fixture |

---

## Checklist Manual do Frontend (Seção 16.9)

| ID | Verificação | Status (sim / não / não verificado) | Observação |
|---|---|---|---|
| FE-C01 | Primeiro uso mostra os 4 interruptores desligados; `Agora não` mantém anônimo e **não** cria usuário. | não verificado | A ser validado na etapa E11 |
| FE-C02 | Ligar um interruptor cria a identidade e persiste após recarregar. | não verificado | A ser validado na etapa E11 |
| FE-C03 | Rota de ônibus mostra até 3 cartões, custo em pt-BR ou "Tarifa não confirmada", aviso e avisos de cobertura. | não verificado | A ser validado na etapa E11 |
| FE-C04 | `Escolher esta rota` aparece só com identidade e histórico ativo. | não verificado | A ser validado na etapa E11 |
| FE-C05 | O assistente responde, mostra respostas rápidas, 👍/👎 e `aviso`. | não verificado | A ser validado na etapa E11 |
| FE-C06 | A conversa volta ao reabrir o app (com consentimento). | não verificado | A ser validado na etapa E11 |
| FE-C07 | "Como apago meus dados?" mostra os dois botões; "Sim, apagar tudo" apaga e volta ao anônimo. | não verificado | A ser validado na etapa E11 |
| FE-C08 | `Meus dados` mostra resumo, exporta JSON e apaga tudo com confirmação. | não verificado | A ser validado na etapa E11 |
| FE-C09 | A rota a pé (`/rotas/reais`) continua funcionando como antes. | não verificado | A ser validado na etapa E11 |
| FE-C10 | Sem API no ar, o app mostra mensagem de erro amigável e não trava. | não verificado | A ser validado na etapa E11 |

---

Validação e revisão pela equipe: PENDENTE.
Conferência das tarifas em fonte oficial pela equipe: PENDENTE.

---

## Módulo de acessibilidade — Raphael

### Apoio de IA
O ChatGPT foi utilizado para explicar conceitos de Python,
apoiar a construção da lógica, revisar o código e planejar testes.
Também auxiliou na correção de erros de digitação, indentação,
importações e caminhos de arquivos.

### Validação crítica
O código foi executado e conferido pelo integrante responsável.
Foram verificados:
- Trechos com passagem sem degraus.
- Barreiras antes e depois de informações desconhecidas.
- Rotas vazias.
- Identificação detalhada de barreiras e pendências.
- Bloqueio de dados inválidos da rota e das necessidades.
- Leitura de uma rota em JSON.
- Tratamento de arquivo inexistente e JSON malformado.

Os testes revelaram problemas que foram corrigidos e testados
novamente, incluindo o nome da exceção JSONDecodeError.

### Limitações
Os dados utilizados são simulados.
A avaliação considera somente a necessidade de passagem sem degraus.
Não certifica a acessibilidade completa de uma rota.
Ainda não há integração com dados reais de segurança pública.
Nenhum modelo de IA externo é executado pelo módulo.

## Segurança das rotas - validação inicial
A IA apoiou o planejamento, a elaboração e a revisão do código de inspeção da planilha e de avaliação temporal das ocorrencias

Validação realizada pelo integrante responsável:
- Execução de sete testes de atualidade, todos aprovados.
-Conferência dos totais por município, categoria e tipo de local.
- Inspeção das datas e dos limites numéricos das coordenadas.
- Identificação de 50 linhas com fato posterior ao registro.

Na execussão de 22/11/2026, com janela experimental de 90 dias:
-331.011 linhas foram selecionadas para São Paulo.
- 39.770 passaram pelo critério temporal.
dessas, 36,475 tinham coordenadas dentro dos limites numéricos.

Limitações:
- As contagens representam linhas, ainda sem duplica;cão.
- Coordenadas numericamente válidas não confirmam localização dentro do município nem precisão geográfica.
- A maior data de registro encontrada foi 30/09/2026.
- A janela de 90 dias é configurável e ainda precisa de avaliação.
- Não há cálculo de segurança de rota nem atualização automática implementados nesta etapa.
## Inspeção de boletins e validação geográfica experimental

A IA apoiou a elaboração dos scripts de inspeção, download do
contorno municipal, validação geométrica e classificação espacial.
A validação crítica realizada pela equipe incluiu execução local,
conferência dos resultados e testes com pontos simulados.

Resultados da execução registrada:
- 35.605 linhas candidatas após os filtros temporais e numéricos.
- Nenhuma repetição exata entre as linhas candidatas.
- 35.397 combinações provisórias de delegacia, ano e número do boletim.
- 203 combinações repetidas, todas com mais de uma natureza criminal.
- Uma combinação com quatro linhas e dois pontos separados por
  aproximadamente 3,22 km foi marcada como pendência de localização.
- 35.572 linhas dentro do contorno municipal.
- 29 linhas fora do contorno.
- Nenhuma linha exatamente na borda.
- Quatro linhas divergentes permaneceram separadas da classificação.

Fonte do contorno:
- API de Malhas do IBGE, município 3550308.
- URL, data de coleta e hash SHA-256 registrados no arquivo
  backend/data/limites/municipio_3550308_fonte.json.

Verificações realizadas:
- Integridade do arquivo comparada ao hash registrado na coleta.
- Estrutura, limites numéricos e fechamento dos anéis.
- Validade geométrica com Shapely.
- Testes de distância com pontos simulados.
- Testes de classificação dentro, fora e na borda.
- Teste da ordem latitude/longitude e conferência dos totais.

Limitações:
- A identificação dos boletins é provisória; combinações não são
  necessariamente ocorrências únicas.
- A referência espacial da planilha criminal ainda precisa ser confirmada.
- A referência temporal e a simplificação da malha precisam ser avaliadas.
- A classificação espacial é experimental, sem tolerância em metros na borda.
- Pontos externos não foram automaticamente considerados erros.
- Nenhum registro da planilha original foi alterado ou excluído.
- Não foi calculada uma pontuação de segurança para as rotas.
- As contagens podem variar conforme a data da consulta e a janela temporal.

Dependências utilizadas nesta etapa: openpyxl e shapely.
## Reorganização das funções geográficas

A IA apoiou a separação das funções geográficas em
backend/src/geografia.py e a criação de testes automatizados.

Validação realizada pela equipe:
- Execução de 12 testes com unittest, todos aprovados.
- Testes de coordenadas inválidas, contornos inválidos e vazios,
  pontos internos, externos, na borda e em buraco do polígono.
- Testes de distância e ordem latitude/longitude.
- Execução completa do script de inspeção após a reorganização.
- Em 24/11/2026, o relatório exportou 29 combinações pendentes,
  representando 32 linhas originais.

Limitações mantidas:
- Referência espacial da base criminal não confirmada.
- Identificação dos boletins provisória.
- Distâncias e classificação espacial experimentais.
- A janela móvel pode alterar as contagens entre execuções.
- Nenhuma alteração foi feita na planilha original.
## Exportação JSON para integração experimental

A IA apoiou a elaboração da exportação estruturada dos grupos,
das pendências e do contexto da análise.

Validação realizada pela equipe em 24/11/2026:
- Execução completa do script de inspeção.
- Exportação de 34.460 grupos provisórios:
  34.431 candidatos experimentais e 29 pendentes.
- Nenhuma linha candidata ficou sem identificação.
- Conferência dos totais e dos identificadores da exportação.
- Releitura do JSON e comparação com o documento preparado.
- Grupos pendentes receberam null no ponto para integração.

Limitações:
- Grupos provisórios não equivalem a ocorrências únicas.
- A referência espacial criminal continua não confirmada.
- Não há pontuação de segurança calculada.
- Identificadores sequenciais valem somente para cada exportação.
- O JSON real foi mantido localmente, fora do repositório.
- O leitor independente e seus testes ainda serão implementados.## Leitura e validação do JSON de segurança

A IA apoiou a criação do módulo backend/src/base_seguranca.py
e dos testes em backend/tests/teste_base_seguranca.py.

Validação realizada pela equipe:
- Execução dos 13 testes automatizados com sucesso.
- Leitura e validação do JSON real exportado.
- Conferência de 34.460 grupos totais, 34.431 candidatos
  experimentais e 29 pendentes.
- Confirmação de que os pendentes ficaram fora da seleção.
- Uso experimental permitido explicitamente na chamada.

Limitações:
- A validação verifica a estrutura e a coerência dos dados,
  não sua veracidade nem a segurança de uma rota.
- A janela temporal é conferida em relação à data de consulta
  registrada no arquivo, não à data de uso pelo passageiro.
- A referência espacial criminal permanece não confirmada.## Reavaliação temporal na data de uso

A IA apoiou a criação do módulo atualidade_base.py e de seus testes.

Validação realizada pela equipe:
- Nove testes automatizados executados com sucesso.
- Fato com exatamente 90 dias permanece elegível.
- Fato com 91 dias sai da seleção.
- Grupos pendentes permanecem fora da seleção.
- A base original não é modificada pela avaliação.
- Uso experimental bloqueado por padrão.

Teste com o JSON real em 24/11/2026:
- 34.431 candidatos elegíveis.
- Nenhum candidato excluído por idade nessa data.
- 29 grupos pendentes mantidos fora da seleção.
- Maior data de registro: 30/09/2026, com defasagem de 55 dias.
- Atualização da fonte não confirmada.

Limitações:
- Elegibilidade temporal não comprova segurança ou cobertura recente.
- A referência espacial criminal continua não confirmada.
- Ainda não foi definido um limite operacional de defasagem da fonte.## Consulta de proximidade de pontos

A IA apoiou a criação de proximidade.py e dos testes automatizados.

Validação realizada pela equipe:
- Onze testes executados com sucesso, usando dados simulados.
- Seleção de grupos dentro do raio, incluindo seu limite.
- Ordenação por distância.
- Rejeição de grupos pendentes e identificadores repetidos.
- Rejeição de coordenadas e raios inválidos.
- Confirmação de que os dados de entrada não foram alterados.

Limitações:
- A consulta considera um ponto isolado, não o percurso completo.
- A distância é aproximada e não acompanha as ruas.
- Os candidatos devem ser previamente validados e reavaliados temporalmente.
- O raio é um parâmetro de consulta, não um limite de segurança.
- Ausência de grupos próximos não significa ausência de risco.## Proximidade ao longo de trajetos

A IA apoiou a criação de proximidade_trajeto.py e seus testes.

Validação realizada pela equipe:
- Dez testes automatizados aprovados com dados simulados.
- Identificação de grupo próximo do meio do percurso.
- Respeito aos segmentos de um trajeto em L.
- Contagem única por grupo em trajetos de ida e volta.
- Rejeição de pendentes, identificadores repetidos e entradas inválidas.
- Preservação dos dados de entrada.

Limitações:
- A linha conecta os vértices na ordem fornecida e precisa representar
  o caminho real.
- Cálculo experimental em projeção local, pressupondo WGS 84.
- Vértices limitados a 20 km do primeiro ponto e raio até 2 km.
- Pré-filtro de processamento de 50 km ao redor do primeiro ponto.
- Os candidatos precisam de validação e reavaliação temporal prévias.
- Proximidade não constitui pontuação de risco ou garantia de segurança.## Consulta integrada de proximidade por rota

A IA apoiou a criação de consulta_rota.py e seus testes.

Validação realizada pela equipe:
- Onze testes automatizados aprovados com dados simulados.
- Integração de trechos de caminhada e pontos de embarque.
- Preservação das associações entre grupos e trechos.
- Contagem única de cada grupo no total da rota.
- Rejeição de trechos inválidos, identificadores repetidos
  e grupos pendentes.
- Preservação dos dados de entrada.

Limitações:
- Os candidatos devem vir da mesma exportação e passar
  previamente pela validação e reavaliação temporal.
- As caminhadas precisam representar o caminho real.
- Não são analisados deslocamentos dentro dos veículos.
- Distâncias aproximadas; não há pontuação de segurança.
- Contagens brutas não determinam qual rota é mais segura.## Integração da análise experimental de rota

A IA apoiou a criação de analise_rota.py e dos testes de integração.

Validação realizada pela equipe:
- Oito testes aprovados com JSON temporário e dados simulados.
- Integração de leitura, validação, atualidade e proximidade.
- Exclusão dos grupos pendentes da seleção.
- Contagem única de grupos associados a vários trechos.
- Distinção entre ausência de candidatos elegíveis e ausência
  de grupos próximos da rota.
- Bloqueio de base inconsistente e uso experimental não autorizado.
- Preservação do arquivo original.

Limitações:
- Não há pontuação de segurança nem recomendação de rotas.
- A referência espacial criminal permanece não confirmada.
- O teste integrado desta etapa utilizou dados simulados.## Demonstração integrada com base real e rota simulada

A IA apoiou a criação de demonstrar_analise_rota.py.

Validação realizada pela equipe em 25/11/2026:
- Leitura do JSON exportado em 24/11/2026.
- Reavaliação temporal: 34.431 candidatos iniciais,
  33.312 elegíveis e 1.119 excluídos por idade.
- Os 29 grupos pendentes permaneceram fora da seleção.
- Consulta com raio de 200 metros em uma caminhada e um
  ponto de embarque fictícios.
- Foram encontrados 28 grupos próximos da caminhada e
  19 próximos do embarque.
- Total de 28 grupos distintos e 47 associações com trechos.
- Nenhum arquivo da base foi alterado.

Limitações:
- O trajeto e o embarque são simulados, não verificados no local.
- Grupos provisórios não equivalem a ocorrências únicas.
- Último registro disponível: 30/09/2026, com defasagem de 56 dias.
- Atualização da fonte e referência espacial criminal não confirmadas.
- Nenhuma pontuação de segurança foi calculada.
- O script depende do JSON local indicado no caminho configurado.## Integração de acessibilidade e proximidade por rota

A IA apoiou a criação de avaliacao_rota.py e seus testes.

Validação realizada pela equipe:
- Oito testes aprovados com dados simulados.
- Uso dos mesmos trechos para acessibilidade e proximidade.
- Preservação das barreiras e das informações pendentes.
- Dados de acessibilidade inválidos bloqueiam a consulta geográfica.
- Rota vazia não executa consulta de proximidade.
- Contagem de grupos sem duplicação entre trechos.

Limitações:
- A acessibilidade verifica somente passagem sem degraus.
- Compatibilidade com esse critério não comprova acessibilidade completa.
- A proximidade não compensa uma barreira de acessibilidade.
- Não há pontuação de segurança nem recomendação automática.
- Tempo e custo ainda não são comparados neste módulo.### Bloqueio de acessibilidade não confirmada

A IA auxiliou na revisão da seleção de rotas e na elaboração
dos testes. A equipe executou e conferiu os resultados.

Quando há necessidade de acessibilidade informada, rotas
incompatíveis ou sem compatibilidade confirmada são retiradas
da seleção. Ganhos de tempo ou custo não compensam esse bloqueio.

O teste de integração anterior foi atualizado porque esperava
rotas sem confirmação de acessibilidade. A nova expectativa
verifica a ausência de recomendações e o motivo do bloqueio.

Validação: 83 testes da pasta backend/tests/rotas passaram.

Limitação: os testes verificam o comportamento do código.
Não confirmam a acessibilidade física dos trajetos nem
validam uma pontuação de segurança criminal.### Integração da acessibilidade com o motor de rotas

A IA auxiliou na criação do adaptador e dos testes.
A equipe executou a suíte de rotas: 95 testes aprovados.

O adaptador consulta os trechos e traduz o resultado da
avaliação para os estados utilizados pelo motor.
Informações ausentes, inválidas ou requisitos não suportados
não são tratados como compatibilidade confirmada.

Foram testados três cenários no motor completo:
passagem confirmada, informação ausente e barreira conhecida.

Limitações: os dados de acessibilidade dos testes são simulados.
A API ainda não foi conectada a uma fonte real por esse adaptador.
Esta etapa não calcula segurança criminal.### Leitura e validade da base simulada de acessibilidade

A IA auxiliou na elaboração do leitor, das validações e dos testes.
A equipe executou os 12 testes, todos aprovados.

A consulta verifica identificador, condição de passagem,
fonte, data de verificação e validade. Informação ausente,
futura ou vencida não confirma acessibilidade.
A consulta preserva os dados originais.

Limitações: a base é simulada e avalia somente passagem
sem degraus. A validade declarada não comprova a condição
física do local. Esta base ainda não foi conectada ao motor.### Conexão da base simulada ao adaptador de acessibilidade

A IA auxiliou na implementação da conexão e dos testes.
A equipe executou a verificação conjunta:
116 testes e 2 subtestes aprovados.

Os trechos são associados explicitamente aos registros da base.
Associação ausente, registro inexistente ou informação vencida
não confirmam acessibilidade. Uma barreira válida é preservada
mesmo quando outro trecho possui informação desconhecida.

A base simulada exige permitir_simulada=True.
As associações dos testes são fictícias e não representam
trajetos reais. A API ainda não utiliza essa conexão.### Teste do fluxo completo de acessibilidade com JSON

A IA auxiliou na elaboração dos testes de integração.
A equipe executou a verificação conjunta com sucesso:
120 testes e 2 subtestes aprovados.

O fluxo testado inclui leitura do JSON, verificação de validade,
adaptador de acessibilidade e seleção de rotas.

Foram avaliados quatro cenários simulados: passagem válida,
informação vencida, barreira conhecida e informação ausente.

Limitação: o teste atribui uma condição uniforme aos trechos.
Não representa o mapeamento de trajetos reais e não conecta
a API a uma fonte real de acessibilidade.### Associação de trechos aos registros de acessibilidade

A IA auxiliou na implementação da identificação dos trechos
e dos testes. A equipe executou a verificação conjunta:
129 testes e 2 subtestes aprovados.

A associação considera tipo, origem, destino, geometria,
operador, linha, viagem e paradas. Trechos sem identificação
suficiente ou sem correspondência retornam None.
Associações duplicadas são rejeitadas.

Limitações: a correspondência é exata e depende de uma rede
com identificadores consistentes. Identificar um trecho
não comprova sua acessibilidade. A nova identificação ainda
precisa ser testada em conjunto com a consulta à base.

## Preparação dos testes para as próximas etapas - 28/11/2026

A IA auxiliou na configuração da descoberta de testes em português,
na inclusão de openpyxl, shapely e pyproj nas dependências e no ajuste
do workflow para a branch raphael/seguranca-rotas e Python 3.13/3.14.

Validação executada em ambiente virtual novo, Python 3.12.14:
305 testes e 22 subtestes aprovados; scripts legados de acessibilidade
e segurança aprovados; pip check sem incompatibilidades.
Foi observado um aviso de depreciação de Starlette/httpx.

As versões da matriz devem ser verificadas pelo GitHub Actions.
Nenhuma regra de recomendação ou interface foi alterada nesta etapa.
Instruções de execução: docs/executar_testes.md.

## Restrição sem degraus no fluxo real - 29/11/2026

A IA auxiliou na correção do endpoint de rotas reais, no tratamento pelo
chat, na limpeza de resultados após mudança de preferências e nos testes.
Enquanto não houver fonte verificada conectada para todo o percurso,
evitar_escadas=True bloqueia a recomendação antes dos provedores, incluindo
o fallback ORS. A consulta sem exigência mantém o aviso NAO_VERIFICADA.

Foram adicionados 15 casos automatizados de contrato HTTP e chat.
O conjunto específico de endereços, chat e novos testes passou (39 casos).
A verificação TypeScript do frontend também passou.
Após atualizar o teste antigo que aceitava a preferência sem confirmação,
a suíte completa passou: 320 testes e 22 subtestes em Python 3.12.14.
Permaneceu o aviso já conhecido de depreciação Starlette/httpx.

Limitações: não foi integrada uma base real de acessibilidade nem foi
certificada a interface com leitores de tela. A verificação manual está
descrita em docs/rotas_reais_sem_degraus.md. Não há cálculo novo de segurança.

## Interface web: preferências e mapa — 30/11/2026

A IA auxiliou na criação de testes Playwright e na correção de três
problemas observados: ausência de aria-checked nas preferências web,
tecla Espaço sem alternar os checkboxes e aviso de percurso inválido no
mapa vazio. Foram acrescentados rótulos explícitos nas preferências e
papel de botão no envio do chat. A lógica nativa de toque foi preservada.

Validação local: TypeScript sem erros e 12 testes Playwright aprovados
(6 cenários em desktop e celular web, Chromium 141). Cobrem bloqueio sem
retirar a necessidade, limpeza de geometria, resposta antiga da busca
inclusive após desmarcar novamente, resposta antiga do chat e teclado.
A suíte foi incluída em um job separado do GitHub Actions.

Limitações: respostas da API e renderizador MapLibre simulados; não se
testaram provedores reais, tiles, Safari, aplicativos nativos, VoiceOver
ou TalkBack. Os testes verificam atributos acessíveis, mas não certificam
acessibilidade universal. Nenhuma pontuação de segurança foi criada.
O relatório de importação SPTrans não foi alterado.

## Preparação da avaliação por teclado e VoiceOver — 03/12/2026

A IA revisou os controles da tela principal. Foi criado um componente
Pressable com papel padrão de botão e contorno de foco no navegador,
preservando papéis explícitos, estilos e eventos dos controles.
Localização, inversão e sugestões do chat passam a expor papel de botão.
Transportes expõem aria-pressed; os painéis expõem aria-expanded.
Ícones decorativos ficam fora dos nomes acessíveis. Localização e envio
do chat são desabilitados enquanto a respectiva solicitação está ativa.

Validação: TypeScript aprovado; 16 testes Playwright passaram em Chromium
(8 cenários por tamanho de tela). Os novos casos exercitam Tab, foco,
inversão por Espaço, seleção por Enter, expansão/recolhimento e envio de
sugestão do chat por Espaço. API e renderizador de mapa são simulados.
O backend não foi modificado nesta etapa.

O roteiro docs/validacao_teclado_voiceover.md foi preparado com referência
aos comandos oficiais da Apple. A execução manual com Safari/VoiceOver
continua pendente. Não se certificaram contraste, zoom, todos os campos,
aplicativos nativos ou acessibilidade universal. Os 12 casos anteriores
foram aprovados pelo usuário no Mac em duas execuções separadas; a causa
das falhas intermitentes anteriores não foi reproduzida nem confirmada.

### Alternativas reais, tarifas e números de imóvel — 04/12/2026

Com apoio de IA, a consulta passou a preservar até três percursos distintos do Transitous e a interface permite alternar mapa/etapas. Foi adicionado número opcional para origem/destino, com indicação de número não confirmado pela fonte. Foram implementadas verificações conservadoras das tarifas MOTIS, sem substituir valores ausentes por gratuidade nem usar preços simulados nas rotas reais.

Validação crítica: testes de alternativas repetidas, limite de três, regras tarifárias, cobertura parcial, moeda/categoria inválida, número ditado e edição do número; testes de interface em computador e celular. Consulta real retornou três percursos, porém sem tarifas, e não confirmou a porta 125 da Rua Mairinque. Os testes de preço usam dados simulados. Permanecem pendentes cobertura real de tarifas/números, homologação de acessibilidade e pontuação criminal. Detalhes em `docs/rotas_reais_enderecos_tarifas.md`.

### Busca por nome incompleto — 04/12/2026

A busca de endereços passou a consultar também o contexto de São Paulo e, para nomes curtos sem tipo de local, uma variante de logradouro. Mescla resultados reais, remove duplicatas e prioriza logradouros correspondentes na capital. Bairro e cidade permanecem visíveis; localidades explicitamente informadas após vírgula são preservadas. Há no máximo três consultas por texto, com cache e intervalo entre chamadas. Resultados parciais são preservados quando uma consulta complementar falha.

Validação: teste real com apenas “Mairinque” retornou “Rua Mairinque, Vila Mariana, São Paulo” em primeiro lugar e manteve o homônimo do Mandaqui. Testes automatizados verificam busca complementar, cache, bairros homônimos, localidade explícita, estabelecimentos, falhas e ausência de resultados. A prioridade usa São Paulo como contexto padrão do protótipo, não a posição GPS da pessoa. A cobertura continua dependendo do Photon/OpenStreetMap; não há garantia de encontrar todo nome incompleto ou erro de digitação, nem confirmação de porta sem número fornecido pela fonte.


### Diagnóstico de cobertura por trecho — 04/12/2026

A IA apoiou a conexão entre identificação exata, consulta temporal e avaliação de passagem sem degraus no módulo cobertura_acessibilidade.py. O relatório preserva fonte e validade e distingue identificação insuficiente, falta de associação, registro ausente, informação ausente, futura ou vencida, passagem e barreira informadas. Foi criado um comando de demonstração com quatro trechos fictícios, data explícita e uso operacional sempre desautorizado.

Validação: 20 novos testes com 8 subtestes; conjunto relacionado com 38 testes aprovado; suíte completa com 367 testes e 30 subtestes aprovada, mantendo o aviso conhecido Starlette/httpx. Demonstrações em 04 e 05/12/2026 verificaram barreira válida e vencimento. Não foram modificados frontend, rotas reais ou políticas de bloqueio. Base real, vistoria de acessos, atualização automática e pontuação criminal continuam pendentes. Instruções em docs/cobertura_acessibilidade.md.


### Formulário local e triagem de evidências — 04/12/2026

A IA auxiliou na criação de coleta_acessibilidade.py, do comando preparar_coleta_acessibilidade.py e do guia de preenchimento. O formulário é criado vazio em Downloads, sem sobrescrever arquivos. A triagem exige campos, fonte, escopo, datas, responsáveis e justificativa da validade; identifica incompletude, vencimento, datas futuras e conflitos de condições vigentes por ID de trecho. Nenhum registro, mesmo completo, é aprovado para uso operacional.

Validação: 22 novos testes passaram; suíte completa com 389 testes e 30 subtestes aprovada, preservando o aviso Starlette/httpx. Criação/validação do formulário foi testada com diretórios temporários e dados fictícios. Não houve coleta real nem validação de fontes, autorização de revisores ou ligação ao roteamento. O leitor SIMULADA e o bloqueio de rotas sem degraus permanecem. Instruções: docs/coleta_evidencias_acessibilidade.md.


## Exportação web do trajeto para avaliação

Implementação com auxílio de IA: botão para baixar somente a alternativa selecionada, preservando etapas, coordenadas e campos recebidos. O arquivo identifica horário de recebimento/exportação, mantém avisos e uso operacional não autorizado. Não exporta histórico do chat ou outras alternativas. O download é local; não aprova acessibilidade nem cria IDs ausentes.

Limites: versão web; validação manual no Safari pendente. Identificadores completos do provedor e importação do arquivo para associação ainda precisam de desenvolvimento. Os testes de interface usam dados simulados, sem evidência física ou consulta real de transporte. Instruções em `docs/exportar_trajeto_avaliacao.md`.

## Busca por entradas e exportação do itinerário

A IA auxiliou na normalização de nomes, distinção de acessos, conservação de horários e IDs do transporte e testes automatizados com dados simulados. O catálogo piloto cobre dois setores do Einstein Morumbi. Éster e Esther Safra são termos de pesquisa informados pelo usuário. A equipe ainda precisa conferir os pontos das portas, a disponibilidade de acessos sem degraus e o funcionamento no Safari com o provedor real. Ver docs/acessos_e_metadados_trajeto.md.

## Entradas mapeadas por estabelecimento

A IA auxiliou na integração entre Photon e Overpass, na seleção de portões e nos testes com respostas simuladas. A consulta usa o contorno do próprio objeto. Os testes verificam a separação de portões, restrições mapeadas, falha do provedor e coordenadas enviadas ao cálculo da rota. A consulta externa de verificação expirou. Falta validar a cobertura real no Safari e conferir as condições físicas. Nenhuma entrada é classificada como acessível apenas por aparecer no mapa.

## Falhas de consulta de portões

A IA auxiliou no diagnóstico e na implementação do catálogo por referência, no tratamento de números agrupados e nos testes. A consulta real ao Photon para Hospital Albert Einstein Morumbi retornou W75490092. O endereço da maternidade retornou 627/701, testado como ponto aproximado. O Overpass principal retornou HTTP 503 no ambiente de desenvolvimento. O teste de interface simulou a indisponibilidade e a seleção do endereço agrupado. A equipe ainda deve conferir no local a posição das entradas e as condições de acessibilidade.

## Comparação dos trajetos na interface

A interface apresenta modais em português e traduz os marcadores START e END apenas na exibição. Os arquivos exportados preservam os valores originais. As alternativas mostram a distância a pé, incluindo a indicação de valor ausente. A explicação da ordem reflete a combinação já usada de duração e caminhada, com prioridade maior quando solicitada. Não houve mudança nos pesos do ranking.

A inspeção do cálculo de tarifas identificou regras fictícias em backend/tests/fixtures/tarifas_demo.json. Essas regras não servem como tarifa real. A integração seguinte requer uma base tarifária oficial vigente, identificação de operador por embarque e escolha do meio de pagamento e perfil tarifário. Tarifas ausentes do provedor permanecem indisponíveis. A avaliação criminal e a confirmação de acessibilidade continuam pendentes para os trajetos reais.

Validação desta alteração inclui TypeScript e testes de interface com respostas simuladas. O teste verifica tradução, distância ausente e preservação dos marcadores originais na exportação.

## Cenários de tarifa municipal

A IA auxiliou na consulta das fontes SPTrans e na implementação de estimativas para dinheiro e Bilhete Único comum, separadas da tarifa informada pelo roteador. A identificação de ônibus municipais usa nome e domínio do operador. Uma consulta real do Transitous retornou SPTRANS e domínio www.sptrans.com.br nas linhas 775F-31 e 6291-10. A regra foi conferida em https://www.sptrans.com.br/tarifas. O prazo operacional de revisão foi definido para 31/12/2026, sem afirmar que seja o término oficial da tarifa. Metrô, trens, outros perfis e atualização automática estão pendentes. Ver docs/estimativas_tarifas.md para condições e cobertura dos testes.

## Número no endereço selecionado

A edição do número agora atualiza o texto principal e inicia nova consulta. Se a rua e a cidade coincidem e há um único resultado com número confirmado, a seleção é refeita. Número compartilhado só permite reconfirmação automática quando conserva as mesmas coordenadas já selecionadas. Resultados ambíguos ou de outro logradouro exigem nova escolha. A interface mostra o endereço completo abaixo do campo e mantém nome_fonte e avisos de aproximação. Editar origem ou destino invalida respostas de rota ainda em andamento. A IA auxiliou na implementação e em testes com resultados simulados para 627/701 e 701. A localização exata da porta continua pendente de conferência.


## Correção da tarifa na virada do dia

A estimativa municipal deixava de aparecer quando os embarques cruzavam meia-noite, mesmo entre dias com a mesma cobrança. O cálculo agora conserva a janela de três horas em datas consecutivas com a mesma condição tarifária. A passagem entre dia gratuito e dia pago permanece pendente de conferência. A interface apresenta o motivo específico de indisponibilidade. Foram adicionados testes para horários locais, UTC, limite da janela e transições de gratuidade. Referência da regra: https://bilheteunico.sptrans.com.br/comum/. A IA auxiliou na implementação; os valores continuam estimativas, sem cobrir todos os operadores e perfis de pagamento.


## Comparação das alternativas exibidas

A interface destaca menor tempo estimado, menor distância a pé e menor custo estimado por cenário de pagamento, apenas entre as alternativas exibidas. Empates recebem destaque em todas as opções correspondentes. Valores ausentes, negativos ou não finitos não são tratados como zero. Custo incompleto em um cenário impede declarar seu vencedor; não se misturam Bilhete Único e dinheiro. Uma única alternativa não recebe rótulo comparativo. Menos caminhada não confirma acessibilidade nem segurança criminal. A IA auxiliou no código e em testes de regras e de seleção pela interface.


## Resumo legível das alternativas

Cartões de rota exibem título e seleção textual, tempo estimado, caminhada, trocas previstas e custos por pagamento em linhas separadas, com fonte de 18 px para os indicadores. O nome do botão permanece estável e recebe descrição associada no navegador e dica acessível nativa. Trocas são estimadas pelas etapas de transporte; etapas consecutivas com o mesmo tripId não contam como novo embarque. Dados ausentes ou modalidade desconhecida exigem conferência. A IA auxiliou na implementação e nos testes de teclado, descrição acessível e contagem. Testes automatizados não substituem validação manual com VoiceOver nem comprovam acessibilidade universal.


## Acesso de teste pelo iPhone na rede local

A API retornava sugestões ao abrir o link diretamente no Safari, mas não autorizava a origem HTTP do frontend na rede local. Foi adicionada a variável CITIZEN_CORS_ORIGINS, com origens completas separadas por vírgulas; as origens localhost existentes permanecem. A configuração ignora entradas vazias e o curinga *, mantendo a autorização explícita por esquema, host e porta. Exemplo de desenvolvimento: CITIZEN_CORS_ORIGINS="http://192.168.0.18:8081" python -m uvicorn backend.src.api:app --reload --host 0.0.0.0 --port 8000. O frontend deve iniciar com EXPO_PUBLIC_API_URL=http://192.168.0.18:8000 npm run web -- --host lan --port 8081. Substituir pelo IP atual do Mac e reiniciar os serviços após alterar variáveis. Usar na rede particular de teste; esta configuração não é autenticação. A IA auxiliou no diagnóstico e em testes de GET, preflight POST, localhost e bloqueio de origens não cadastradas.


## Altura do mapa no layout móvel

Após teste no iPhone, a captura mostrou o painel de trajetos sobrepondo o mapa. O contêiner utilizava flex:0 no layout em coluna. Foram substituídos os atalhos flex por flexGrow, flexShrink e flexBasis explícitos: no celular, flexBasis auto e flexShrink zero preservam a altura do conteúdo. Foi adicionado teste de limites dos painéis, altura do mapa, seleção de alternativa e mudança de orientação. A IA auxiliou no diagnóstico e na correção; a verificação automatizada com viewport móvel não substitui novo teste no Safari do iPhone.


## Estimativa inicial de metrô e trem

Fontes consultadas em 18/12/2026: https://www.metro.sp.gov.br/sua-viagem/bilhetes-cartoes/ , https://www.sptrans.com.br/tarifas e https://www.metro.sp.gov.br/sua-viagem/horarios/ . Valores unitário 540 centavos e integrado comum 938 centavos. A nova tabela é revisável até 31/12/2026, prazo interno de conferência, não data oficial de fim da tarifa. A identificação usa o GTFS integrado publicado pela SPTrans, com domínio e códigos de linhas delimitados; não confunde publicador com operadora. Suporta um acesso aos trilhos e até três ônibus distintos na janela comum de três horas, entrada nos trilhos nas primeiras duas horas. QR Code e dinheiro são cenário separado sem integração. Domingo gratuito não zera a tarifa dos trilhos. Transferências reconhecidas inicialmente: Paraíso e Ana Rosa (1/2), Sé (1/3) e Vila Prudente (2/15), com mesmo identificador e nome de estação, caminhadas internas e horário diurno compatível; pressupõe permanência na área paga. Reentrada, transferências não cadastradas e linhas com regras especiais não recebem preço inventado. Na faixa potencial de Madrugador (4h a 6h15), somente QR Code é estimado, pois partida do trem não comprova hora da catraca. Benefícios pessoais, vale-transporte e operadores não identificados permanecem fora do escopo. Testes cobrem limites temporais, UTC, dias gratuitos, imutabilidade, códigos inválidos e transferências. A IA auxiliou na pesquisa oficial, implementação e testes; não comprova a tarifa efetivamente debitada.


### Busca das Secretarias de Saúde — 19/12/2026

- IA auxiliou na reprodução da lacuna do Photon e na inclusão das sedes municipal e estadual no catálogo de endereços documentados, com fontes institucionais e data de consulta.
- Nomes de secretarias/prefeituras não recebem o prefixo de rua na busca complementar.
- Testes verificam homônimos, esferas distintas, outras cidades, falha do provedor e ausência de confirmação do número. Detalhes e fontes em `docs/busca_secretarias_saude.md`.
- Limitação observada: o mapa confirmou o número municipal 172, mas não o estadual 188. O catálogo não inventa coordenadas nem autoriza acessibilidade; o ponto estadual continua pendente de confirmação.


### Hospital Paulista e correspondência por nome — 19/12/2026

- Reproduzida consulta no Photon que retorna Hospital Santa Catarina, Avenida Paulista, para `Hospital Paulista`.
- Catálogo documentado inclui Hospital Paulista na Rua Doutor Diogo de Faria, 780, Vila Clementino, São Paulo; fonte institucional: https://www.hospitalpaulista.com.br/institucional/ (consulta em 19/12/2026). Nenhuma coordenada de porta foi cadastrada ou presumida.
- Sugestões da capital priorizam nome exato do estabelecimento antes de correspondência de logradouro. Demais resultados não são renomeados nem excluídos; localidade explícita preserva ordem do provedor.
- Testes cobrem nome versus avenida, município explícito e catálogo quando o provedor só retorna Santa Catarina. O catálogo cobre casos documentados, não todos os estabelecimentos da cidade.

- Verificação externa: a consulta do endereço retornou segmentos da rua e imóveis de outros números, sem confirmar 780. O endereço será exibido, mas sua geolocalização precisa de confirmação; não associar o hospital ao número 539 nem a um centroide de rua.


### Catálogo CNES de São Paulo — 20/12/2026

- IA auxiliou a importação em fluxo do ZIP JSON oficial do CNES, filtrando município 355030 e registros sem motivo de desativação, com SQLite local e substituição atômica. A base não acompanha o Git; instalar com `python -m backend.src.importar_cnes`.
- Busca por nome/endereço normaliza acentos e abreviações, prioriza nome exato e sinaliza correção aproximada. Sem correspondência, mantém Photon. Coordenadas fora do contorno ou inválidas não viram pontos de rota.
- Validação real: 647.084 registros lidos, 30.019 importados da capital, 28.937 com coordenadas aprovadas na triagem e 1.082 somente como endereço. Hospital Paulista e Sírio-Libanês encontrados sem rede; erro `hospital paulsita` recuperou Hospital Paulista.
- Limites: triagem geométrica e ausência de motivo de desativação não comprovam porta, precisão, funcionamento atual ou acessibilidade. Data de importação não é vistoria. Nenhuma API de segurança ou acessibilidade é liberada por este catálogo.
- Validação: 502 testes de backend e 30 subtestes, TypeScript sem erros, dois testes de interface (desktop/celular) aprovados. Aviso preexistente de depreciação Starlette permanece. Fontes e procedimento em `docs/catalogo_saude_cnes.md`.


### 21/12/2026 — Tarifa da transferência Luz (linhas 1 e 11)

- Problema observado na gravação Hospital Paulista → Hospital Santa Marcelina: custo indisponível em trajetos com troca entre as linhas 1–Azul e 11–Coral.
- Consulta real ao Transitous confirmou dois IDs distintos para Luz: `br-sao-paulo_18872` (L1) e `br-sao-paulo_18940` (L11). A igualdade de IDs anteriormente exigida impedia a estimativa.
- Catálogo ampliado somente para esse par documentado, nos dois sentidos. Exige caminhada explícita entre os IDs, nomes e linhas correspondentes, sequência temporal coerente e transferência entre 04h40 e antes de 00h00. Não libera qualquer caminhada pelo nome da estação.
- Referência oficial conferida: https://www.metro.sp.gov.br/pt_BR/sua-viagem/horarios/ — Luz, Linha 11-Coral. Identificadores conferidos no endpoint público https://api.transitous.org/api/v6/plan em 21/12/2026.
- Testes cobrem dois ônibus municipais + metrô + trem, domingo/dia útil, sentidos inversos, IDs divergentes, ausência de caminhada, desvio, horários inválidos e passagem pela meia-noite. Reexecução com itinerários reais retornou estimativas para as opções municipais; uma opção ARTESP permaneceu indisponível.
- Limitações: valores continuam estimados por forma de pagamento; dependem da permanência na área paga e das condições declaradas. Não valida acessibilidade, não inclui ônibus intermunicipais e não altera a vigência da tabela de tarifas (revisão até 31/12/2026).


### 21/12/2026 — Transferência Chácara Klabin (linhas 5 e 2)

- Relato do usuário: rota Eucaliptos → Trianon-Masp com custo indisponível, embora fosse somente metrô.
- Consulta real ao Transitous reproduziu a troca entre `br-sao-paulo_9206443` (L5) e `br-sao-paulo_9206550` (L2). Incluído esse par no catálogo, nos dois sentidos, sem relaxar as verificações de caminhada, IDs, linhas e horários.
- Integração gratuita e horário 04h40–00h00 conferidos em https://www.metro.sp.gov.br/pt_BR/sua-viagem/horarios/. O cálculo conservador exige o embarque seguinte antes de meia-noite e permanência na área paga.
- Validação: testes dos dois sentidos, divergências de estação/linha, caminhada ausente, desvio e horários fora da janela; reprodução com resposta real do provedor passou a estimar uma entrada de R$ 5,40 (crédito comum ou QR Code unitário), conforme tabela vigente do projeto.
- A revisão da tabela permanece limitada a 31/12/2026; a mudança não certifica acessibilidade ou condições operacionais atuais.


### 21/12/2026 — Busca geral combinada com CNES

- Corrigido bloqueio da busca geral quando CNES encontrava correspondência parcial. CNES e Photon agora são consultados e ordenados juntos; uma clínica dentro de um shopping não substitui a busca pelo shopping.
- Photon limitado à região atendida e ampliado para 40 candidatos; até 20 sugestões ordenadas, oito inicialmente visíveis e botão para mostrar mais. Nome e localidade explícita preservados; falha da busca geral gera aviso de cobertura parcial.
- Consultas reais confirmaram o Shopping Cidade São Paulo na Avenida Paulista, tanto com o nome completo quanto com “Cidade São Paulo”. Testes verificam manutenção do Hospital Paulista, mistura das fontes, ausência de coordenadas, número, duplicação e localidades.
- Não há promessa de base completa. Escala depende de provedor/índice geral sustentável e atualizado, além do CNES. Detalhes e referências em `docs/busca_enderecos_fontes.md`.


### 21/12/2026 — Rascunhos de coleta gerados do trajeto exportado

- Implementada a conversão TRAJETO_PARA_AVALIACAO 1.0 → COLETA_PENDENTE, via `python preparar_coleta_acessibilidade.py --trajeto arquivo.json`.
- Caminhadas geram rascunho próprio; transporte separa embarque, condições da viagem e desembarque. IDs, geometria e horários do provedor são preservados como contexto de planejamento, sem se tornarem evidências.
- Referências T1/T2 são locais à exportação. IDs de trecho/evidência, condição observada, datas, fonte e validade não são inventados; associação continua sujeita a revisão.
- Validação de estrutura, ordem e valores das coordenadas, limites de tamanho/etapas e contagens. Ausência de geometria, IDs, contagens e segmentos do provedor é explicitamente relatada.
- Testes usam dados fictícios, verificam cópia sem mutação, campos pendentes, modalidades, metadados ausentes, rejeições e criação sem sobrescrita. Não conecta os rascunhos ao roteamento nem libera rotas reais.

### 23/12/2026 — Fichas locais para revisão da coleta

- Toda nova coleta recebe fichas HTML de leitura e impressão; `--relatorio coleta.json` também gera fichas de uma coleta existente sem alterar o original. A data é explícita ou usa o dia atual em São Paulo.
- Relatório reutiliza a triagem documental, preservando pendências, conflitos, validade e o bloqueio operacional. Fontes e datas de planejamento não são apresentadas como observações físicas.
- HTML independente de internet, sem scripts ou recursos externos; conteúdo da coleta é escapado. Navegação por fichas, textos em português, layout móvel e impressão com espaço para anotações. Não é editor: anotações precisam ser transcritas para o JSON, validadas e o relatório regenerado.
- Testes com dados fictícios verificam estados, campos faltantes, conflito entre fontes, coleta vazia, preservação de arquivos, conteúdo HTML externo e saídas sem sobrescrita. Não inclui revisão assinada, autorização de revisores ou integração operacional.


### 23/12/2026 — Contexto dos endereços e transferências na coleta

- Exportação preserva os pontos selecionados na consulta que produziu o resultado, incluindo somente o acesso escolhido e os avisos; não inclui outras sugestões. Nomes e acessos não se tornam evidência física.
- Coleta conserva os dados originais do provedor e usa os nomes selecionados nas descrições START/END. Arquivos antigos são aceitos sem inventar os nomes ausentes.
- Transferências com geometria sem pontos distintos são separadas como TRANSFERENCIA_A_CONFERIR apenas quando os IDs das paradas e dos trechos vizinhos correspondem. Não há aprovação automática ou remoção das etapas.
- Testes fictícios verificam contexto, cópia sem mutação, ausência de seleção, compatibilidade legada, identificadores divergentes e condições desconhecidas. Relatório apresenta endereços e avisos como planejamento. Arquivo real enviado pelo usuário foi analisado localmente, sem inclusão no repositório.
