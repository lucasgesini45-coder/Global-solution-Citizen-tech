# Acessos de estabelecimentos e detalhes do itinerário

## Busca por acesso

A busca de endereço continua usando Photon. Um catálogo separado permite apresentar acessos documentados de um estabelecimento, inclusive quando o nome popular não retorna no geocodificador. Os registros estão em `backend/data/acessos_locais.json`; a lógica de correspondência normaliza maiúsculas e acentos, sem substituir automaticamente um local por outro.

Nesta primeira cobertura, o Einstein Morumbi tem dois acessos documentados: maternidade no Bloco D e oncologia/hematologia no Bloco A. Não é uma lista completa de entradas do hospital nem cobertura de toda a cidade. Outros hospitais, estações e estabelecimentos podem ser adicionados ao mesmo catálogo, com fonte e consulta registradas.

A fonte institucional informa acesso da maternidade pela Avenida Albert Einstein, 701, Bloco D, 3º andar. A busca aceita Éster/Esther Safra como termos indicados pelo usuário; a denominação oficial não foi confirmada. Não há coordenadas de porta cadastradas ou acessibilidade aprovada por esse catálogo.

Ao digitar o estabelecimento, a pessoa escolhe **Buscar endereço deste acesso**. A interface pesquisa a rua/número documentados e exige selecionar um resultado do mapa. O aviso de porta não confirmada permanece após a seleção. Se o provedor falhar, o catálogo ainda pode informar os acessos; ele não inventa coordenadas. O endereço do prédio não comprova a localização exata de uma entrada em outro nível.

Fonte: https://www.einstein.br/n/unidades/einstein-morumbi — conteúdo oficial consultado por busca em 10/12/2026; abertura direta indisponível, resultado indexado pode estar defasado. Confirmar condições com a instituição antes do uso. Revisão do catálogo é manual nesta etapa, não atualização diária automática.

## IDs e horários do transporte

O adaptador preserva em `metadados_provedor` os nomes de campos da API MOTIS: agencyId, routeId, tripId, directionId, startTime, endTime, scheduledStartTime, scheduledEndTime, realTime e IDs from/to. Paradas listadas preservam stopId, parentId, horários, fuso e plataforma quando presentes. No itinerário são preservados id, startTime e endTime. Texto vazio ou tipo inválido resulta em null; nenhum nome é convertido artificialmente em ID.

`duracao_segundos` mantém a duração recebida sem arredondar para minutos. O total pode incluir componentes não detalhados nos trechos; não classificamos uma diferença automaticamente como espera. Os horários são textos fornecidos pela fonte, sem conversão ou validação cronológica nesta entrega. `realTime` refere-se aos dados do provedor, não a rastreamento da pessoa.

A geometria continua sem retas inventadas. Etapas sem geometria suficiente continuam omitidas da representação existente; os contadores `quantidade_etapas_provedor` e `quantidade_etapas_sem_geometria` tornam essa lacuna explícita. Dois pontos idênticos recebem `geometria_sem_deslocamento` e aviso; em WALK a interface mostra **Etapa a conferir**. Não transformamos isso automaticamente em espera, caminhada comprovada ou acesso sem degraus.

O exportador existente preserva esses novos campos da alternativa selecionada. É preciso fazer nova consulta e exportação; arquivos antigos não ganham IDs retroativamente. A associação automática com a base de evidências continua pendente de adaptação e revisão.

Contrato consultado: https://github.com/motis-project/motis/blob/master/openapi.yaml (MOTIS API v6, schemas Leg, Place e Itinerary).

## Validação e limites

Testes com respostas simuladas verificam IDs distintos para paradas de mesmo nome, tempos sem arredondamento, valores ausentes/invalidos, transferência sem deslocamento, metadados na alternativa final e etapas omitidas. Testes de interface verificam escolha de acesso sem coordenada presumida, aviso persistente e indicação de caminhada indefinida. Nada nesta entrega confirma tarifa, segurança criminal, rampa, elevador ou veículo acessível. Não foram implementados compartilhamento ao vivo ou botão de emergência.

## Outras entradas

Para qualquer estabelecimento, se o Photon devolver entradas identificadas por `osm_key=entrance`, a busca exibe a referência do portão quando disponível. A busca ignora entradas identificadas como restritas, de serviço, de emergência ou somente saída. O provedor pode omitir esses atributos ou retornar somente o prédio. Uma sugestão do mapa não comprova acesso público.

Após escolher um setor do catálogo, a interface aceita apenas resultados com logradouro e cidade correspondentes e número confirmado ou compartilhado explicitamente pela busca. Os endereços cadastrados seguem o formato logradouro, número, bairro, cidade. Se a fonte não confirmar, a pessoa pode localizar o ponto manualmente.

## Consulta de entradas pelo contorno

Em origem ou destino, procure o estabelecimento. Em uma sugestão com **Ver entradas no mapa do local**, abra a lista e escolha a entrada desejada. A escolha substitui o ponto geral pelo nó mapeado e invalida o trajeto anterior. Para usar o ponto geral, selecione a sugestão original. Se o mapa falhar ou não fornecer entradas, essa opção permanece disponível.

A consulta é opcional. O backend usa o tipo e o identificador OpenStreetMap da sugestão do Photon. A rota GET `/enderecos/entradas?ref=W123` aceita referências de vias e relações. O servidor consulta nós com a etiqueta entrance ou barrier=gate na própria via ou nos contornos externos de uma relação multipolígono. Nenhuma busca por proximidade associa portas vizinhas. O serviço externo recebe a referência pública consultada, que pode revelar o local de interesse. O pedido de entradas não inclui o outro extremo da viagem ou o perfil de acessibilidade.

A cobertura depende das etiquetas. Um estabelecimento representado só por um ponto, uma entrada afastada do contorno ou um setor interno podem exigir o catálogo institucional. A consulta omite restrições explícitas conhecidas, mas o mapa pode estar incompleto. Nomes e referências identificam portões quando disponíveis. As coordenadas distinguem opções sem identificação suficiente. A equipe deve confirmar horários, restrições e acessibilidade em campo.

A variável OVERPASS_API_URL permite configurar outro servidor compatível. O protótipo usa o serviço público sob demanda, cache em memória por períodos de 15 minutos e intervalo mínimo de 1,2 s entre novas consultas por processo. Para escala, planejar infraestrutura própria ou contratada. Dados © [colaboradores do OpenStreetMap](https://www.openstreetmap.org/copyright). Referências técnicas [Photon](https://github.com/komoot/photon/blob/master/docs/api-v1.md) e [Overpass QL](https://wiki.openstreetmap.org/wiki/Overpass_API/Overpass_QL).

## Quando o mapa não mostra as entradas

A sugestão do Photon pode trazer acessos do catálogo pelo identificador exato do estabelecimento, mesmo que a pessoa pesquise apenas uma parte do nome. Ao expandir a sugestão, os endereços documentados aparecem independentemente do Overpass. O Einstein Morumbi foi associado a W75490092. Outras unidades não herdam os acessos desse edifício. A referência precisa ser revisada se o objeto mudar no mapa.

Consultas bem-sucedidas sem resultados e falhas do serviço têm mensagens distintas. A consulta também busca portões marcados no próprio contorno, mantendo o filtro de restrições conhecidas. Um ponto com vários números (por exemplo, 627/701) pode ser escolhido como aproximação para 701, com aviso, se a rua e a cidade forem compatíveis. O campo numero_confirmado permanece falso. Uma rua sem número não substitui a entrada documentada.
