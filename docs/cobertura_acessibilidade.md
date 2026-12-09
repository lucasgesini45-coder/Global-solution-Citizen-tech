# Diagnóstico de cobertura de acessibilidade

Etapa da frente de Raphael, 04/12/2026. Uso experimental com base SIMULADA.

## O que foi conectado

`diagnosticar_cobertura` conecta a identificação exata do trecho, a consulta da base com validade e o adaptador de avaliação existente. O relatório explica por que cada trecho tem informação de passagem, barreira ou pendência. Não altera o planejamento real nem remove o bloqueio de percurso sem escadas.

Campos por trecho: posição na rota, descrição, ID associado, motivo, condição válida de passagem, fonte, data de verificação, validade e próxima ação sugerida. O resumo conta posições na rota, não locais únicos. Repetir o mesmo trecho conta duas posições; associações ambíguas continuam rejeitadas.

Motivos:

| Motivo | Próxima ação |
| --- | --- |
| IDENTIFICACAO_INSUFICIENTE | Completar geometria ou identificadores antes de associar evidências |
| SEM_ASSOCIACAO | Documentar a correspondência exata com um registro |
| TRECHO_NAO_ENCONTRADO | Corrigir referência ou cadastrar o registro com evidência |
| INFORMACAO_AUSENTE | Obter condição, fonte, data e validade |
| VERIFICACAO_FUTURA | Conferir a data; não utilizar a informação futura |
| INFORMACAO_VENCIDA | Reverificar a condição, sem simplesmente estender a validade |
| BARREIRA_INFORMADA | Procurar alternativa e verificar seus acessos |
| PASSAGEM_INFORMADA | Acompanhar validade; não extrapolar para outros requisitos |

## Executar, na raiz do projeto

Com o ambiente virtual ativo:

```bash
python -m backend.tests.teste_cobertura_acessibilidade
python demonstrar_cobertura_acessibilidade.py
```

A demonstração usa **data fixa de 04/12/2026**, quatro trechos fictícios e a base simulada já existente. Não utiliza sua posição, não consulta provedores e não modifica arquivos. Resultado esperado:

- avaliação simulada: INCOMPATIVEL;
- quatro trechos: uma passagem informada, uma barreira e dois pendentes;
- uso_operacional_autorizado: false.

Para observar o vencimento, sem alterar os registros:

```bash
python demonstrar_cobertura_acessibilidade.py --data 2026-12-05
```

Resultado esperado: NAO_VERIFICADA, com dois registros vencidos, uma informação ausente e um trecho sem associação. Uma barreira vencida é desconhecida, não passagem confirmada.

## Contrato e limites

- Exige `permitir_simulada=True`; o leitor atual rejeita base declarada REAL.
- Recebe uma `Rota` do motor e pares `(Trecho documentado, id_registro)`; não converte automaticamente respostas Transitous.
- Caminhadas dependem de geometria exata; transporte depende também de operador, viagem, linha e paradas. Sentido/caminho diferente não reutiliza comprovação.
- Informação inválida não é silenciosamente aprovada. Erros de estrutura geram ValueError.
- Necessidades adicionais aparecem como não avaliadas. Uma barreira válida prevalece sobre informação ausente para a exigência sem degraus.
- Fonte e validade são declarações dos registros. O relatório não verifica fisicamente a fonte nem concede autorização operacional, inclusive quando a avaliação simulada é COMPATIVEL.
- Avalia passagem sem degraus, não largura, inclinação, piso tátil, deficiência auditiva, acessibilidade universal ou segurança criminal.
- O diagnóstico contém descrições de trechos; não compartilhar rotas pessoais sem cuidado com privacidade. A demonstração contém apenas nomes fictícios.

## Próxima entrega

Usar os motivos de pendência para preparar a coleta de evidências reais: selecionar um percurso pequeno, identificar seus acessos, registrar fonte, data, escopo e responsável pela verificação. Definir processo de revisão e validade antes de aceitar uma base real. O contrato de coleta não deve ser preenchido com estimativas geradas pela IA. A API pública continua bloqueando a exigência sem degraus enquanto não houver essa comprovação conectada.
