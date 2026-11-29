# Executar os testes do projeto

Na raiz do repositório, ative o ambiente virtual e instale as dependências:

```bash
python -m pip install -r backend/requirements.txt
python -m pytest -q
```

O arquivo `pytest.ini` limita a descoberta padrão a `backend/tests` e inclui
os padrões `test_*.py` e `teste_*.py`. Não é mais necessário informar
`-o "python_files=test_*.py teste_*.py"` no comando.

Para conferir especificamente os scripts antigos que usam asserts no nível
do módulo, sem funções de teste coletáveis:

```bash
python -m backend.tests.teste_acessibilidade
python -m backend.tests.teste_seguranca
```

Esses scripts também são importados durante a coleta completa, mas suas
verificações não aparecem como casos individuais na contagem do pytest.

## Automação no GitHub

O workflow `.github/workflows/testes.yml` executa o backend com Python 3.13
e 3.14 em pull requests e nas branches já configuradas, incluindo
`raphael/seguranca-rotas`. A verificação TypeScript do frontend é mantida
uma vez, no job Python 3.13.

## Validação desta alteração

Em ambiente virtual novo com Python 3.12.14:

- `python -m pytest -q`: 305 testes e 22 subtestes passaram.
- Scripts de acessibilidade e segurança: executados com sucesso.
- `python -m pip check`: sem dependências incompatíveis.
- Um aviso de depreciação do TestClient Starlette/httpx foi observado;
  não impediu a suíte e deve ser acompanhado na atualização da API.

A execução local não certifica as versões 3.13/3.14: a matriz no GitHub
deve confirmar esses ambientes. Esta etapa prepara a validação técnica;
não implementa interface universal nem comprova acessibilidade física.
