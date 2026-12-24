# Coleta de evidências de passagem sem degraus

Atualização: 23/12/2026. Frente de acessibilidade e segurança de Raphael.

## Objetivo

Preparar registros documentados por trecho para revisão humana. O formulário pode receber informações reais coletadas pela equipe, mas **não é a base operacional de acessibilidade**. Não há conversão automática para a base simulada nem liberação de rotas reais. Cadastro completo significa somente que os campos exigidos foram preenchidos.

## 1. Criar o formulário local

Na raiz do projeto, com o ambiente virtual ativo:

```bash
python preparar_coleta_acessibilidade.py
```

O comando cria um JSON vazio em `Downloads/rotaviva_coleta`, com nome único, e mostra o caminho. Não sobrescreve coletas anteriores. O arquivo contém um registro em branco; nenhum local, condição ou validade é inventado. Abra o arquivo pelo VS Code. Para acrescentar evidências, inclua novos objetos na lista `registros`, com identificadores de evidência diferentes.

### Fichas para ler e imprimir

Cada nova coleta também cria um HTML com o mesmo nome, para abrir no Safari ou em outro navegador. As fichas mostram resumo documental, campos faltantes e dados declarados, com espaço para anotações na impressão. A página é somente de leitura: não salva anotações nem modifica o JSON. Transcreva as evidências documentadas para o JSON e valide novamente.

Para preparar a coleta a partir do trajeto exportado pelo aplicativo, use `--trajeto` conforme [exportar_trajeto_avaliacao.md](exportar_trajeto_avaliacao.md). Cada coleta de trajeto também recebe suas fichas HTML.

Para gerar fichas de uma coleta existente, digite `python preparar_coleta_acessibilidade.py --relatorio ` com um espaço ao final, arraste o JSON da coleta para o terminal e pressione Enter. Deve ser uma **coleta**, não a exportação original da rota. Exemplo de formato:

```bash
python preparar_coleta_acessibilidade.py --relatorio "/caminho/da/coleta.json"
```

O comando imprime o caminho do novo HTML em `Downloads/rotaviva_coleta`. Abra-o com duplo clique. No Mac, use **Arquivo → Imprimir** no navegador para imprimir ou salvar em PDF. O JSON original é preservado. Para repetir a triagem com outra data, acrescente `--data AAAA-MM-DD`. O relatório não se atualiza ao editar o JSON: gere-o novamente depois das alterações.

As fichas funcionam sem internet ou servidor. Não usam scripts, fontes externas, imagens remotas ou consulta de referências. Textos externos são escapados antes de aparecer no HTML. A triagem é a mesma de `--validar`, incluindo conflitos e informações vencidas. Nenhuma ficha aprova acessibilidade. Os comandos aceitam arquivos de até 10 MB. Revise a privacidade antes de compartilhar relatórios com locais e evidências.

## 2. Preencher somente o que estiver documentado

| Campo | O que registrar |
| --- | --- |
| id_evidencia | Identificador único desta evidência; exemplo de formato: EVIDENCIA_001 |
| id_trecho | Identificador do trecho ao qual se refere; precisa de correspondência revisada com o percurso |
| descricao_local | Local e acesso exatos, incluindo entrada/lado/sentido quando relevantes |
| escopo_observado | Limites do segmento observado; não extrapolar uma entrada para toda a estação ou rota |
| tipo_fonte | VISTORIA, PUBLICACAO_OPERADOR ou RELATO_USUARIO |
| referencia_fonte | URL, documento ou referência do arquivo de evidência guardado pela equipe |
| condicao | SEM_DEGRAUS, COM_DEGRAUS ou DESCONHECIDA |
| data_observacao | Data documentada da observação/atualização da condição, em AAAA-MM-DD; não inventar a partir do dia do download |
| valido_ate | Limite de validade proposto com justificativa; requer revisão, não é preenchido automaticamente |
| justificativa_validade | Base usada para propor o prazo; ainda sujeita à revisão |
| responsavel_coleta | Código do colaborador responsável pela coleta |
| responsavel_revisao | Código de quem deverá revisar a evidência; preencher não comprova que a revisão ocorreu |
| observacoes | Notas opcionais, sem informações pessoais desnecessárias |

Deixe campos vazios quando não houver informação; o relatório indicará as pendências. Use DESCONHECIDA se não for possível determinar a condição. Não estimar condições físicas com IA. Use códigos internos para os responsáveis e mantenha os contatos fora do arquivo compartilhado. Não incluir diagnósticos, documentos pessoais, rostos ou trajetos privados desnecessariamente. Antes de publicar evidências, conferir privacidade e permissão de compartilhamento.

Um elevador informado como operacional ou uma entrada com rampa, isoladamente, não comprova passagem sem degraus em todo o trecho. Não se expor a trajetos perigosos para completar o cadastro.

## 3. Conferir o preenchimento

O comando de criação já imprime a linha completa para conferir o arquivo. Exemplo de formato (substituir pelo caminho exibido):

```bash
python preparar_coleta_acessibilidade.py --validar "/caminho/da/coleta.json"
```

A data padrão é o dia atual em São Paulo. Para repetir uma análise histórica:

```bash
python preparar_coleta_acessibilidade.py --validar "/caminho/da/coleta.json" --data 2026-12-04
```

A análise é somente de leitura. Não muda o arquivo, não baixa referências e não verifica a autenticidade da fonte.

| Resultado | Significado |
| --- | --- |
| PREENCHIMENTO_PENDENTE | Faltam campos; o relatório lista quais |
| DATA_FUTURA | Observação posterior à data da análise |
| INFORMACAO_VENCIDA | Validade declarada já terminou |
| CONDICAO_DESCONHECIDA | Dados preenchidos, mas condição não determinada |
| PENDENTE_REVISAO | Campos completos e datas vigentes; ainda exige análise humana |
| CONFLITO_ENTRE_FONTES | Condições divergentes e vigentes atribuídas ao mesmo id_trecho; conferir também se os escopos realmente coincidem |

IDs de evidência duplicados, datas inválidas, validade anterior à observação e valores fora do contrato são rejeitados. Arquivo vazio não representa cobertura completa. Todas as respostas mantêm `uso_operacional_autorizado: false`. Uma barreira vencida continua sem comprovação atual; não vira passagem liberada.

## Limites e próxima integração

Esta etapa não inclui upload de fotos, assinatura de revisão, autorização de revisores, auditoria de mudanças ou integração das evidências ao roteamento. A associação ainda precisa verificar geometria, sentido, acessos, operador e paradas conforme o tipo de trecho. O sistema compara conflitos por id_trecho; não decide qual fonte é verdadeira nem interpreta o texto do escopo.

O leitor de acessibilidade existente continua aceitando apenas SIMULADA. O bloqueio da API de rotas reais permanece. Antes de incorporar evidências operacionais, definir quem revisa, como comprova a revisão, como registra conflitos/alterações e quando revalida cada tipo de condição. O critério desta coleta é somente passagem sem degraus; os demais requisitos de acessibilidade e a análise criminal são etapas separadas.

## Testes

```bash
python -m pytest backend/tests/test_coleta_acessibilidade.py -q
```

Os testes usam dados fictícios e diretórios temporários: formulário vazio, registros completos ainda pendentes, datas, conflitos, campos inválidos, duplicatas, preservação de entradas e criação de arquivos sem sobrescrita. A coleta local não deve ser adicionada ao Git como dado real sem revisão específica.
