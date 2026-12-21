# Busca geral de endereços e estabelecimentos

Atualização: 21/12/2026.

## Correção implementada

O catálogo CNES complementa a busca geral OpenStreetMap/Photon. Uma correspondência no CNES não interrompe a consulta ao mapa. Antes, “Cidade São Paulo” encontrava unidades de saúde com “Cidade” no nome e “Shopping Cidade São Paulo” encontrava uma clínica no Shopping Tatuapé, impedindo que o próprio shopping aparecesse.

As fontes são combinadas e ordenadas pelo nome digitado, com preferência pela localidade explicitamente informada ou pela capital quando não houver localidade. Nomes completos e expressões contidas no nome ficam antes de coincidências parciais. Endereços e números não são inventados nem confirmados apenas por similaridade textual.

A consulta ao Photon solicita até 40 candidatos dentro da região já atendida pelo protótipo, em vez de filtrar somente os dez primeiros candidatos de uma consulta mundial. São retornadas até 20 sugestões ordenadas; a interface apresenta oito inicialmente, com “Mostrar mais endereços”. O usuário continua escolhendo o ponto.

Falhas do mapa preservam resultados locais, acompanhados de aviso explícito de lista incompleta. Sem nenhuma fonte utilizável, a falha continua sendo informada. A mudança não autoriza rotas acessíveis sem evidências.

## Validação

- Consultas reais “Cidade São Paulo” e “Shopping Cidade São Paulo”, com a base CNES importada, encontraram o Shopping Cidade São Paulo na Avenida Paulista.
- Regressões verificam mistura das fontes, hospital com nome exato, localidade explícita, resultados além dos dez primeiros, duplicatas e manutenção da indicação de número não confirmado.
- Interface: expansão e reinício da lista, seleção de coordenadas, procedência CNES e aviso de busca parcial em desktop e celular web.

## Cobertura e operação

Esta correção não representa um catálogo completo de todos os endereços. O CNES é específico de saúde; o OpenStreetMap depende dos dados cadastrados e da atualização do índice do provedor. Números de imóveis, lojas internas e entradas podem faltar. A lista de sugestões é um recorte de uma consulta, não um inventário de toda a cidade.

Para operação em escala, é necessário um geocodificador geral próprio ou contratado, atualização periódica do índice e testes de cobertura com ruas, bairros e categorias variadas. Um cadastro validado de correções pode complementar as fontes; não deve substituir a busca geral por uma lista manual fechada. O servidor Photon de demonstração é destinado a consultas ocasionais, sem garantia de disponibilidade.

## Referências técnicas

- API e parâmetros de área/posição: https://github.com/komoot/photon/blob/master/docs/api-v1.md
- Limites do servidor de demonstração: https://github.com/komoot/photon/blob/master/README.md
- Catálogo de saúde: `docs/catalogo_saude_cnes.md`.
