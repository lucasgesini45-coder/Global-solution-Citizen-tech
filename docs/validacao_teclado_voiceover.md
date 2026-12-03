# Validação por teclado e VoiceOver no Mac

Este roteiro verifica uso da interface. Não confirma acessibilidade física
das ruas, estações ou veículos. A aprovação automatizada em Chromium não
substitui este teste com leitor de tela ou a avaliação com usuários.

## Abrir o aplicativo

No primeiro terminal, na raiz do repositório:

```bash
source .venv/bin/activate
python -m uvicorn backend.src.api:app --reload
```

Mantenha esse terminal aberto. Em um segundo terminal, na raiz:

```bash
cd frontend
EXPO_PUBLIC_API_URL=http://127.0.0.1:8000 npm run web
```

Abra no Safari o endereço exibido pelo Expo. Os comandos mantêm os
servidores em execução; só digite comandos adicionais em outro terminal.
Para parar um servidor ao terminar, pressione Control + C no terminal dele.

## Primeiro: teclado, sem leitor de tela

Use Tab para avançar e Shift + Tab para voltar. Se o Safari pular botões,
confira sua opção de navegação por Tab nas configurações avançadas.
Não confunda o atalho Command + F5 do VoiceOver com Control + C do terminal.

- [ ] Atravessar os controles sem usar o mouse e sem ficar preso.
- [ ] Identificar visualmente o controle em foco pelo contorno.
- [ ] Alternar transporte com Enter ou Espaço.
- [ ] Marcar/desmarcar preferências com Espaço.
- [ ] Abrir e fechar o laboratório com Espaço.
- [ ] Preencher origem/destino, alcançar a sugestão com Tab e selecionar com Enter.
- [ ] Acionar a inversão e conferir a troca dos endereços.
- [ ] Enviar uma pergunta usando o botão do chat pelo teclado.
- [ ] Pedir um percurso sem escadas e verificar o aviso de falta de confirmação.
- [ ] Confirmar que esse bloqueio mantém a preferência marcada.

## Depois: VoiceOver

Ative/desative com Command + F5. Outra opção é Ajustes do Sistema >
Acessibilidade > VoiceOver. Se aparecer o tutorial inicial, siga o diálogo.
Por padrão, o modificador VO pode ser Control + Option; VO + Espaço
aciona o item no cursor do leitor. A configuração do Mac pode alterar
esses comandos.

- [ ] Ouvir nomes claros para Origem, Destino, localização e inversão.
- [ ] Ouvir o nome do transporte e seu estado de botão pressionado.
- [ ] Ouvir se cada preferência está marcada ou desmarcada.
- [ ] Ouvir o estado expandido/recolhido do laboratório.
- [ ] Entender as mensagens de erro sem depender da cor ou do mapa.
- [ ] Encontrar e ler o resultado do chat e as instruções textuais de percurso.
- [ ] Não ouvir códigos de ícones decorativos como parte dos nomes.

Não registrar aprovação sem executar. Respostas externas podem falhar por
indisponibilidade; distinguir essa falha de um controle inacessível.
O mapa por clique não é requisito para informar origem e destino:
os campos de endereço são a alternativa textual a ser validada.

## Registro da avaliação manual — pendente

| Item | Resultado |
| --- | --- |
| Data e avaliador | A preencher |
| macOS e Safari | A preencher |
| VoiceOver ativado | Não avaliado |
| Navegação completa por teclado | Não avaliado |
| Estados e mensagens anunciados | Não avaliado |
| Dificuldades encontradas e passos para repetir | A preencher |

Permanecem pendentes testes de zoom, contraste, leitor de tela em celular,
leitura fácil e sessões com idosos e pessoas com diferentes necessidades.
Este roteiro não constitui certificação de acessibilidade universal.

Fontes dos comandos:
- Apple, ativar/desativar VoiceOver: https://support.apple.com/en-gb/guide/voiceover/vo2682/mac
- Apple, primeiros passos com VoiceOver: https://support.apple.com/en-euro/guide/voiceover/vo4be8816d70/mac
