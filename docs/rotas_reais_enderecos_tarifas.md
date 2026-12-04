# Rotas reais, números de imóvel e tarifas

## Comportamento implementado em 04/12/2026

- A consulta Transitous solicita alternativas e tarifas (`numItineraries=12`, `withFares=true`).
- São exibidos até três percursos distintos, com seleção que atualiza o mapa e as etapas. Variações de horário da mesma linha e geometria não são novas alternativas.
- A ordenação mantém o critério existente de duração com penalidade de caminhada. Não é uma classificação de segurança criminal nem uma garantia de menor preço.
- Quando houver menos de três percursos, a interface explica essa limitação. A restrição de acesso sem degraus continua bloqueando rotas sem comprovação.
- A resposta preserva os campos da primeira rota na raiz, por compatibilidade, e adiciona `alternativas` e `aviso_alternativas`.
- Cada campo de endereço possui um número opcional. A consulta também aceita “Rua Mairinque, número 125”. O número separado substitui um número anterior separado por vírgula.
- Sugestões informam se o número coincide com `housenumber` da fonte. Isso não comprova a posição da entrada. Sem coincidência, mostram um aviso persistente; conferir o ponto no mapa é necessário. Não interpolamos portas entre coordenadas.

## Custos

O backend interpreta `fareTransfers` do MOTIS somente quando todos os embarques estão cobertos, os produtos são inequívocos, a categoria é padrão (ou não foi especificada) e a moeda é BRL. Regras de transferência A_AB, A_AB_B e AB são respeitadas. Produtos alternativos, perfis não padrão, valores inválidos ou cobertura incompleta resultam em custo indisponível. Não somamos automaticamente tarifas simuladas nem aplicamos tarifa municipal a qualquer ônibus da região metropolitana.

Caminhada exclusiva não tem tarifa de transporte. Para transporte público, valor desconhecido nunca é zero. Tarifas retornadas são informações do provedor e podem depender do meio de pagamento indicado pelo produto; conferir com o operador.

A consulta real de verificação em 04/12/2026 retornou três alternativas, mas nenhuma tarifa. A busca por Rua Mairinque, 125, São Paulo retornou ruas sem confirmação do número. O tratamento de preços foi validado com respostas simuladas; esta verificação não comprova disponibilidade de preços na fonte de São Paulo.

## Pendências para uso operacional

- Conectar uma fonte de tarifas por operador, vigência, perfil e meio de pagamento quando o GTFS não oferecer preços completos.
- Ampliar a cobertura de números de imóveis e entradas acessíveis com fonte geográfica apropriada.
- Homologar os trajetos em campo e com pessoas usuárias de recursos de acessibilidade.
- Segurança criminal permanece sem pontuação validada. Três alternativas não significam três rotas comprovadamente seguras.

## Referências técnicas

- MOTIS OpenAPI: https://github.com/motis-project/motis/blob/master/openapi.yaml
- Photon: https://github.com/komoot/photon/blob/master/docs/api-v1.md
- Transitous: https://transitous.org/api/

## Execução local

Manter dois terminais abertos. Na raiz, com o ambiente Python ativo:

```sh
python -m uvicorn backend.src.api:app --reload
```

Em outro terminal, na pasta `frontend`:

```sh
EXPO_PUBLIC_API_URL=http://127.0.0.1:8000 npm run web
```

Depois de atualizar o código, reiniciar o frontend e atualizar a página. O backend com `--reload` recarrega os módulos alterados.
