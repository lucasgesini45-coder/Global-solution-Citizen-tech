# Exportar o trajeto selecionado para avaliação

Na versão web, consulte uma rota e escolha uma alternativa. Ao final das etapas, use **Exportar trajeto para avaliação**. O navegador solicitará um download JSON chamado `rotaviva_trajeto_rotaN_...json`.

O arquivo contém somente a alternativa selecionada: fonte, etapas, traçado, tempos, tarifa quando informada e avisos recebidos. Não inclui o histórico do chat nem a lista de outras alternativas. Coordenadas estão em latitude/longitude. O arquivo contém localização; compartilhe com os responsáveis pela avaliação, sem publicá-lo no GitHub.

## Contrato 1.0

- `tipo_documento`: TRAJETO_PARA_AVALIACAO.
- `alternativa_selecionada`: posição da alternativa na consulta (começa em 1); não é um ID estável de rota.
- `exportado_em`: instante UTC da exportação.
- `resposta_recebida_em`: instante UTC em que a resposta foi aceita pela interface; não é horário de partida, coleta da fonte ou vistoria.
- `rota`: dados da alternativa, sem `alternativas` e `aviso_alternativas`.
- `uso_operacional_autorizado`: false. Exportar não libera uma rota acessível.
- `limitacoes`: limites da documentação e da geometria recebida.

O adaptador Transitous preserva os identificadores e horários disponíveis em metadados_provedor. Nomes não substituem IDs. A associação automática com evidências ainda exige adaptação e revisão dos acessos. Consulte docs/acessos_e_metadados_trajeto.md.

O documento não é uma base de acessibilidade, nem um formulário COLETA_PENDENTE. Não enviar diretamente ao validador `preparar_coleta_acessibilidade.py --validar`. Para criar um formulário por etapa, use agora a opção `--trajeto`, descrita abaixo. A conversão mantém condições e evidências em branco.

O botão é exclusivo da versão web nesta entrega. Aplicativos nativos precisam de uma implementação própria de salvar/compartilhar. A exportação é local, sem nova requisição à API. Mudanças que limpam a rota retiram também o botão. Custos desconhecidos e acessibilidade não verificada são mantidos no arquivo.

## Verificação

```bash
cd frontend
npx --no-install tsc --noEmit
npm run test:interface
```

Os testes usam respostas simuladas e leem o JSON baixado. Conferem seleção da segunda alternativa, geometria, campos adicionais recebidos, avisos, tarifa desconhecida, exclusão das demais alternativas e do chat, ausência de IDs inventados em rota única e remoção do botão após mudar a necessidade de acessibilidade. Testes em Chromium para desktop e celular web não substituem validação manual no Safari.


## Preparar a coleta a partir do arquivo exportado

Na raiz do projeto, execute `python preparar_coleta_acessibilidade.py --trajeto `, incluindo um espaço depois da opção. Antes de pressionar Enter, arraste o JSON baixado para o terminal do Mac para inserir o caminho; então pressione Enter. Também é possível escrever o caminho entre aspas:

```bash
python preparar_coleta_acessibilidade.py --trajeto "/caminho/do/trajeto_exportado.json"
```

O caminho é um exemplo: use o arquivo efetivamente exportado. O comando salva uma nova coleta em `Downloads/rotaviva_coleta`, sem modificar o trajeto original nem sobrescrever arquivos. Ele imprime o comando completo para validar o preenchimento.

Cada caminhada gera um rascunho; cada etapa de transporte gera três: embarque, viagem e desembarque. Modais ainda não reconhecidos recebem uma tarefa de revisão. Isso é uma divisão inicial: fontes ou condições diferentes podem exigir outros registros.

A referência local T1/T2 vincula o rascunho à cópia da etapa em `contexto_trajeto.etapas`. Ela não preenche `id_trecho`, não cria identificador estável de infraestrutura e não aprova associação. Geometria e metadados são copiados para planejamento; datas de exportação e viagem não se tornam datas de vistoria. `condicao` permanece DESCONHECIDA; fonte da evidência, validade, responsável e escopo observado permanecem vazios.

O relatório aponta etapas ausentes, caminhadas sem traçado e IDs de transporte faltantes. Uma exportação parcial não passa a ser uma coleta completa. A validação continua retornando PREENCHIMENTO_PENDENTE, sem autorização operacional, até que haja preenchimento; mesmo um registro preenchido exige revisão humana.

Arquivos precisam seguir o contrato 1.0, declarar latitude/longitude e uso operacional falso, ter até 10 MB e de 1 a 200 etapas. Estruturas e coordenadas inválidas são rejeitadas. Não inclui análise criminal nem avaliação de acessibilidade universal. Mantenha arquivos com percursos reais fora do GitHub.


## Endereços selecionados e transferências (23/12/2026)

Novas exportações incluem `contexto_selecao` com os pontos selecionados na consulta aceita: nome, coordenadas, fonte, número e avisos disponíveis, entrada de mapa e somente o acesso documentado escolhido. Não exportam a lista de outras sugestões. Trocar a alternativa preserva o contexto da consulta; limpar o resultado também limpa esse contexto.

O gerador mantém os nomes `START`/`END` e demais dados originais em `dados_exportados`. Nas descrições das fichas, usa os nomes selecionados quando disponíveis e exibe os avisos do acesso no relatório. Isso não certifica que o ponto corresponde à porta nem valida acessibilidade. Arquivos antigos continuam aceitos, com origem/destino explicitamente pendentes; não é possível recuperar do JSON antigo nomes que não foram exportados. Para preservar esses dados, recalcule no aplicativo atualizado e exporte novamente.

Uma etapa WALK interna sem pontos distintos vira `TRANSFERENCIA_A_CONFERIR` somente quando está entre etapas de transporte e os quatro identificadores coincidem: destino do veículo anterior, origem e destino da transferência, origem do próximo veículo. Nomes iguais não bastam. A ficha continua com condição DESCONHECIDA e exige conferência da ligação física, sem inferir ausência de degraus ou de caminhada.

Testes unitários da exportação (sem navegador):

```bash
node --test frontend/tests/unit/exportarTrajeto.test.cjs
```
