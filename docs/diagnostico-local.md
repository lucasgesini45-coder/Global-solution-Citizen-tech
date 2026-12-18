# Diagnóstico local do Rota Viva — 17/12/2026

Base a56b9ee, Windows, Python 3.13.17 em .venv e Node 26.15.0. A primeira coleta encontrou bloqueios transitórios de DLLs do SciPy e scikit-learn pelo Windows. A repetição funcionou sem mudar a política do sistema.

## Reprodução no PowerShell a partir da raiz

```powershell
py -3.13 -m venv .venv
.venv/Scripts/python -m pip install -r backend/requirements.txt coverage
$env:CITIZEN_MODO = "teste"
.venv/Scripts/python -m coverage run --source=backend.src -m pytest backend/tests -q
.venv/Scripts/python -m coverage json -o cobertura-testes.json
.venv/Scripts/python -m backend.tests.verificar_cobertura
Push-Location frontend
npm.cmd ci
.\node_modules\.bin\tsc.cmd --noEmit
Pop-Location
```

## Integração local

O TypeScript passou. Em servidor Uvicorn temporário, GET /health, /temas, /rotas/exemplo e /agente/historico/status responderam 200 com a origem http://localhost:8081 autorizada. POST /rotas/reais com objeto vazio retornou 422. O SQLite preservou o usuário de teste após fechar e reabrir o arquivo.

O verificador agora aceita caminhos Windows e Linux. Os testes do importador gravam relatórios em diretórios temporários. A meta continua em 85% por módulo crítico.

## Próxima validação

Executar o fluxo de rota no Expo com GPS real, conferir o histórico em PostgreSQL isolado com CITIZEN_TEST_POSTGRES_URL e importar o GTFS regional em banco descartável. A verificação HTTP local cobre a comunicação da API, sem comprovar o percurso em dispositivo ou a persistência após deploy.

## Resultados

A suíte registrou 540 testes aprovados, 35 subtestes aprovados, um teste PostgreSQL ignorado e um aviso de depreciação do TestClient com httpx. Os oito módulos críticos ficaram entre 85,47% e 99,48%. Após ampliar o isolamento para os três arquivos de teste GTFS, os 43 testes desses arquivos passaram sem alterar o relatório SPTrans versionado.
