# Caso de coleta: Einstein Morumbi → Sírio-Libanês Bela Vista

## Definição confirmada pelo usuário

- Origem: saída principal do Bloco A do Hospital Albert Einstein, unidade Morumbi.
- Destino: entrada principal do Hospital Sírio-Libanês, unidade Bela Vista, na Rua Dona Adma Jafet.
- Modalidade: transporte público e caminhada.

Essas descrições delimitam a intenção da consulta. Não confirmam coordenadas, número da porta, condição física ou operação de elevadores. Nenhum itinerário foi selecionado nesta etapa.

## Modelo preparado

Arquivo: `backend/data/coleta_modelos/einstein_sirio_pendente.json`.

Há dois rascunhos: saída do Einstein e entrada do Sírio-Libanês. Ambos têm condição DESCONHECIDA. ID de trecho, fonte, datas, validade e responsáveis permanecem vazios. Os IDs de evidência identificam cadastros em preparação, não evidências já obtidas. Os escopos descrevem o que verificar, não uma vistoria realizada.

O campo `contexto_percurso` registra apenas o planejamento. A triagem atual não usa esse campo para calcular nem aprovar rotas. Dois rascunhos não significam que a rota tenha só dois trechos.

## Conferir sem alterar o modelo

Na raiz do projeto, com o ambiente virtual ativo:

```bash
python preparar_coleta_acessibilidade.py --validar backend/data/coleta_modelos/einstein_sirio_pendente.json
```

Resultado esperado: dois registros em PREENCHIMENTO_PENDENTE e uso_operacional_autorizado=false.

## Criar uma cópia de trabalho no Mac

```bash
mkdir -p "$HOME/Downloads/rotaviva_coleta"
cp -n backend/data/coleta_modelos/einstein_sirio_pendente.json "$HOME/Downloads/rotaviva_coleta/einstein_sirio_pendente.json"
open "$HOME/Downloads/rotaviva_coleta"
```

O parâmetro `-n` preserva uma cópia já existente. Editar a cópia local pelo VS Code; não publicar informações pessoais ou evidências no repositório sem revisão.

## Ordem do trabalho

1. Localizar e confirmar os dois acessos no mapa; não usar automaticamente o centro do hospital como a porta.
2. Consultar um itinerário no aplicativo, selecionando “Todos” para transporte público. Registrar data/hora da viagem e a alternativa selecionada. Essa consulta exploratória não comprova acessibilidade.
3. Separar cada caminhada, espera, embarque, deslocamento no veículo, baldeação, desembarque e acesso final que de fato estiver presente. Não cadastrar linhas, paradas ou geometrias presumidas.
4. Identificar precisamente cada segmento e associá-lo ao registro pertinente. Não reutilizar uma vistoria de outro acesso, direção ou viagem.
5. Reunir fontes sobre as condições desses segmentos e fazer a triagem documental. Condições de veículo, parada e estação podem exigir verificações distintas.
6. Submeter as evidências e o prazo de validade à revisão. Uma fonte sobre a rampa de uma entrada não comprova todo o percurso.

O aplicativo continuará bloqueando recomendações com exigência sem degraus sem comprovação conectada. Não desmarcar essa necessidade para transformar a consulta exploratória em recomendação acessível.

## Verificação desta entrega

O modelo foi carregado pelo avaliador existente: dois rascunhos pendentes, condições desconhecidas e ausência de associação. Nenhum código de roteamento mudou; nenhuma inspeção física ou consulta de itinerário foi realizada para este caso. Elaborado com auxílio de IA a partir das unidades e modalidade confirmadas pelo usuário.
