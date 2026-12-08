# Coleta piloto por trechos: Rota 1 Einstein → Sírio-Libanês

## O que foi observado na interface

Transcrição da gravação enviada pelo usuário: alternativa de 54 minutos, cinco etapas. Esses tempos não são horários atuais confirmados. A gravação não fornece os identificadores das paradas, a geometria completa nem prova dos acessos hospitalares. START e END são os textos mostrados pelo aplicativo.

| Etapa | Informação exibida | O que falta verificar |
|---|---|---|
| 1 | START → R. Pe. Lebret; caminhada, 7 min | Porta de saída, calçadas, travessias e ponto de embarque |
| 2 | 775F-10, sentido Hosp. Das Clínicas; até Mário Ferraz, 19 min | Identificação das paradas e viagem, espera, embarque, veículo e desembarque |
| 3 | Mário Ferraz → Mário Ferraz; caminhada, 2 min | Pontos distintos, lado da rua, travessias e percurso de transferência |
| 4 | 8605-10, sentido Term. Bandeira; até Getúlio Vargas B/C, 21 min | Identificação das paradas e viagem, espera, embarque, veículo e desembarque |
| 5 | Getúlio Vargas B/C → END; caminhada, 5 min | Calçadas, travessias e acesso à entrada pretendida do hospital |

## Formulário preparado

`backend/data/coleta_modelos/einstein_sirio_rota1_pendente.json` contém cinco rascunhos. Os dois rascunhos anteriores dos acessos hospitalares foram preservados no arquivo original.

O campo adicional `escopo_planejado` orienta a coleta. `escopo_observado` permanece vazio até haver documentação. A triagem existente não interpreta os campos extras de planejamento e não os utiliza para liberar rotas.

Na raiz do projeto:

```bash
python preparar_coleta_acessibilidade.py --validar backend/data/coleta_modelos/einstein_sirio_rota1_pendente.json
```

Resultado esperado: **5 PREENCHIMENTO_PENDENTE**, `uso_operacional_autorizado: false`.

Crie uma cópia para preencher, preservando o modelo:

```bash
mkdir -p "$HOME/Downloads/rotaviva_coleta"
cp -n backend/data/coleta_modelos/einstein_sirio_rota1_pendente.json "$HOME/Downloads/rotaviva_coleta/einstein_sirio_rota1_pendente.json"
```

Os cinco rascunhos são uma divisão inicial do trabalho, não cinco provas suficientes. Separe evidências quando fontes, datas, condições ou escopos forem distintos. Embarque e desembarque podem exigir registros próprios. Não preencher fonte, responsável, validade ou condição por suposição.

## Como evitar repetir a coleta em cada rota

Já existe associação por chave exata em `backend/src/associacao_acessibilidade.py`. Um registro pode ser encontrado em mais de uma rota quando o trecho tem a mesma chave. Caminhadas exigem geometria; transporte exige operador, linha, viagem e paradas. A consulta da base avalia a validade da informação separadamente.

Isso ainda não é um catálogo urbano de calçadas e acessos: caminhos parcialmente sobrepostos, geometrias diferentes ou nomes diferentes não são automaticamente equivalentes. Não enfraquecer essa comparação para aumentar artificialmente a cobertura. A base conectada atual permanece simulada.

Próximos passos de desenvolvimento:

1. Exportar do aplicativo os trechos da alternativa escolhida com coordenadas, IDs do provedor e data/hora da viagem.
2. Conferir os acessos pretendidos e segmentar onde existirem condições físicas distintas.
3. Criar um catálogo de elementos com IDs estáveis e associações explícitas; distinguir infraestrutura fixa de veículo/viagem.
4. Reutilizar evidências revisadas somente dentro do escopo, direção e validade documentados.
5. Priorizar lacunas compartilhadas por várias rotas, sem considerar ausência de relatos como confirmação de passagem.

Esta entrega prepara o roteiro; não implementa exportação da interface, catálogo urbano, aprovação de evidências ou integração operacional real. Não calcula segurança criminal, tarifas ou acessibilidade universal. Não altera o bloqueio de rotas sem confirmação de passagem sem degraus.

## Validação

Modelo conferido pelo avaliador existente: cinco registros pendentes, sem IDs de trecho e sem aprovação operacional. Conteúdo elaborado com auxílio de IA a partir da gravação e das funções existentes, sem consulta externa para afirmar condições físicas.
