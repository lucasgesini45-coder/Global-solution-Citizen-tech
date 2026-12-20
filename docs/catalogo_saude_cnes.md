# Catálogo de estabelecimentos de saúde de São Paulo

Implementação de 20/12/2026. Fonte pública oficial:
https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/CNES/cnes_estabelecimentos_json.zip

O catálogo cobre os estabelecimentos presentes no CNES com município 355030
(São Paulo), nome e logradouro, sem motivo de desativação informado. Isso não
comprova funcionamento atual, atendimento ao público, convênio ou acessibilidade.
Não é um catálogo de todos os comércios, serviços e endereços da cidade.

## Instalar ou atualizar no computador que executa a API

Na raiz do projeto, com `.venv` ativa, execute:

```bash
python -m backend.src.importar_cnes
```

O comando baixa o ZIP oficial (~66 MB na validação), mostra progresso e lê seu
JSON em blocos. O JSON descompactado tem ~655 MB, mas não é carregado inteiro na
memória nem extraído em disco. Aguarde a mensagem `Catálogo salvo em`.

O banco SQLite fica em `backend/data/catalogos/cnes_sp.sqlite3` (~8,3 MB no teste).
Não é enviado ao GitHub. Cada computador/servidor precisa executar a importação.
O aplicativo no iPhone usa a base do servidor, sem precisar baixar o catálogo.
Com a API em execução, faça uma nova busca; não precisa reiniciar para trocar a
base. Após atualização do código, o servidor com `--reload` recarrega os módulos.

Para usar um ZIP já baixado ou testar fora da base padrão:

```bash
python -m backend.src.importar_cnes --arquivo /caminho/cnes_estabelecimentos_json.zip --destino /caminho/cnes_sp.sqlite3
```

A API aceita a variável `CITIZEN_CNES_DB` para selecionar outro banco. O parâmetro
`--destino` do importador não altera essa variável automaticamente.

A atualização é explícita: repita o comando quando quiser obter uma nova versão.
Ainda não há agendamento automático. A importação só substitui o banco anterior
após concluir e verificar o novo; download, layout, ZIP, duplicidade ou JSON
inválidos não apagam a base existente. Uma importação sem registros é rejeitada.

## Busca e apresentação

- Busca local por nome, rua, número e bairro; sem acentos e sem distinção de caixa.
- Abreviações `Hosp.`, `Dr.`, `Av.` e `R.` são normalizadas.
- O nome exato vem antes de correspondência apenas no endereço, dentro dos
  candidatos recuperados. Cada consulta devolve até oito opções.
- Se não houver correspondência, pode sugerir correção de uma palavra com cinco
  ou mais letras, com aviso `Nome semelhante ao digitado`. Sempre exige seleção.
- Mantém código CNES e endereço para distinguir unidades. Não funde cadastros com
  códigos distintos, mesmo no mesmo prédio.
- Consultas atendidas localmente não aguardam Photon. Sem correspondência, a busca
  geral permanece. Sem banco instalado/corrompido, usa o provedor anterior.
- Registros sem coordenada utilizável aparecem como endereço, sem ponto. Ao buscar
  esse endereço com número, o Photon pode complementar a localização.
- Aviso da procedência e da incerteza aparece na sugestão e após selecionar.
- O catálogo hospitalar é independente das regras de restrição sem degraus, que
  continuam bloqueando rotas sem comprovação.

## Triagem e rastreabilidade

As coordenadas devem ser finitas, respeitar limites numéricos e estar cobertas
pelo contorno municipal disponível em `backend/data/limites`. Essa verificação
pressupõe compatibilidade longitude/latitude dos dados. **Passar na triagem não
comprova precisão, endereço correspondente, porta ou passagem sem degraus.**
Pontos ausentes, inválidos ou externos não são corrigidos por aproximação.

O arquivo observado não informa a data de verificação de cada estabelecimento.
O banco guarda fonte, hash SHA-256 do ZIP, data UTC da importação, Last-Modified
HTTP quando baixado pelo comando e contagens. Data de importação não é data de
vistoria nem competência cadastral. Não armazenamos CPF/CNPJ, e-mail, telefone,
razão social ou dados de profissionais; apenas nome público, CNES e localização.

O vocabulário de correção é recarregado quando o arquivo muda. Consultas SQLite
são somente leitura, sem criar banco ausente. SQL usa parâmetros; termos FTS são
construídos apenas com tokens normalizados. O banco é substituído atomicamente.

## Validação com a fonte real

Na importação realizada durante o desenvolvimento:

| Resultado | Registros |
|---|---:|
| Lidos da fonte nacional | 647.084 |
| Outros municípios | 602.864 |
| São Paulo com motivo de desativação | 14.201 |
| Importados de São Paulo | 30.019 |
| Com coordenada aprovada na triagem | 28.937 |
| Sem coordenada utilizável | 1.082 |

Hospital Paulista (CNES 2080974) encontrado na Rua Doutor Diogo de Faria, 780;
`hospital paulsita` também o recuperou em primeiro lugar, com aviso de semelhança.
Hospital Sírio-Libanês e Hospital Santa Catarina foram recuperados por nome.
A fonte é atualizada externamente; novas importações podem ter totais diferentes.

Os testes automatizados usam dados fictícios e banco temporário, nunca a base
real instalada pelo usuário. Cobrem filtros, erro de digitação, número, outra
cidade, pontos inválidos, preservação da base em falhas, ausência de rede no
resultado local e exibição do aviso na interface desktop e celular.
