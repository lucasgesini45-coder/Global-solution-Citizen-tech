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

Os identificadores só são preservados se estiverem presentes na resposta recebida. Atualmente o adaptador Transitous não repassa todos os IDs de viagem, operador e parada necessários para a associação do motor. Nomes não substituem esses IDs. O arquivo permite conferir o traçado, mas a associação automática completa ainda requer evolução do adaptador e revisão dos acessos.

O documento não é uma base de acessibilidade, nem um formulário COLETA_PENDENTE. Não enviar diretamente ao validador `preparar_coleta_acessibilidade.py --validar`. A importação e conversão desse novo contrato serão uma etapa posterior, com validação de estrutura e sem inventar informações ausentes.

O botão é exclusivo da versão web nesta entrega. Aplicativos nativos precisam de uma implementação própria de salvar/compartilhar. A exportação é local, sem nova requisição à API. Mudanças que limpam a rota retiram também o botão. Custos desconhecidos e acessibilidade não verificada são mantidos no arquivo.

## Verificação

```bash
cd frontend
npx --no-install tsc --noEmit
npm run test:interface
```

Os testes usam respostas simuladas e leem o JSON baixado. Conferem seleção da segunda alternativa, geometria, campos adicionais recebidos, avisos, tarifa desconhecida, exclusão das demais alternativas e do chat, ausência de IDs inventados em rota única e remoção do botão após mudar a necessidade de acessibilidade. Testes em Chromium para desktop e celular web não substituem validação manual no Safari.
