# Busca das Secretarias de Saúde de São Paulo

## Correção e limites — 19/12/2026

Reproduzida a busca `Secretaria de Saúde, São Paulo` no Photon: os resultados
incluíam órgãos de outros municípios, sem as duas sedes da capital. Acrescentar
um viés geográfico não recuperou as sedes. A busca por nome não comprova ausência
do estabelecimento; São Paulo também pode ser interpretado como estado.

O catálogo existente de endereços documentados agora oferece duas opções acima
das sugestões do mapa ao pesquisar `secretaria de saude` (com ou sem acentos):

- **Municipal**: Rua Doutor Siqueira Campos, 172, Liberdade, São Paulo.
  Fonte: https://prefeitura.sp.gov.br/web/saude/w/acesso_a_informacao/servidores-e-contatos
  Página institucional datada de 11/12/2026. Páginas antigas ainda mostram General
  Jardim, 36; não foi adotado esse endereço como sede atual. O contato atual
  informa 172, embora documentos antigos de mudança mencionem 176.
- **Estadual**: Avenida Doutor Enéas de Carvalho Aguiar, 188, São Paulo.
  Fonte: https://www.saude.sp.gov.br/resources/ses/perfil/cidadao/homepage-new/outros-destaques/plano-de-dados-abertos-2026/21032026_plano2026.pdf
  Endereço institucional na página 2 do PDF (Plano de Dados Abertos 2026).

Fontes consultadas em 19/12/2026. As sedes não representam todos os setores ou
serviços de atendimento. Confirmar o setor antes da visita.

## Comportamento

- `secretaria municipal saude` e `secretaria estadual saude` distinguem os órgãos.
- Localidade explícita diferente, como Osasco ou Santo André, não seleciona os
  registros da capital. O catálogo não altera nem oculta resultados do provedor.
- O botão de busca do endereço utiliza o fluxo já existente: pesquisa rua/número
  e só oferece ponto compatível com rua, cidade e número do acesso documentado.
- Os registros continuam disponíveis se o provedor não responder. Não contêm
  coordenadas inventadas nem confirmam acesso sem degraus.
- Nomes iniciados por `secretaria` ou `prefeitura` não geram mais uma consulta
  complementar indevida começando por `Rua`.

Na consulta externa de validação, o Photon retornou o número 172 na rua municipal.
Para a estadual, retornou segmentos da avenida sem número 188, inclusive com
variação na grafia do logradouro. Portanto o endereço estadual aparece no
catálogo, mas seu ponto exato ainda exige confirmação no mapa; nenhuma porta foi
presumida e o filtro de correspondência permanece intacto.

## Validação

Testes automatizados cobrem consulta genérica, acentos, diferenciação municipal/
estadual, outras cidades, ausência/falha do provedor e número não confirmado.
O teste no iPhone deve conferir as duas opções e a busca do endereço municipal.
A cobertura de todos os órgãos da cidade ainda depende de dados e manutenção do
catálogo/provedor; estes dois registros não resolvem todas as lacunas do mapa.
