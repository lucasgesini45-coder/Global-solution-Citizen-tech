# Auditoria geométrica das caminhadas — Pessoa 2
07/12/2026. Artefato fixo 16078169170, workflow 47863048381, base bc91ea8. Índices 5,1,5,1,1,1,1,16,4,11,1,2 (H08 alternativa revisada 16).
 
Método: somar distâncias Haversine entre coordenadas consecutivas das polilinhas WALK do próprio Transitous, raio terrestre 6371000 m. Não mede via pedonal independente, escadas, desníveis ou acessibilidade. Executado localmente nos dados reais arquivados. 31 etapas WALK, 30 com distância e geometria, maior diferença absoluta 2,345 m por etapa. Uma etapa H04 reporta zero e dois pontos coincidentes; coerência numérica não comprova deslocamento físico nulo.
 
| Caso | Caminhada app (m) | Soma de geometria disponível (m) |
|---|---:|---:|
| H01 | 600 | 601,31 |
| H02 | 311 | 312,30 |
| H03 | 1216 | 1219,51 |
| H04 | 37 | 38,06 |
| H05 | 168 | 168,83 |
| H06 | 46 | 47,48 |
| H07 | 256 | 257,94 |
| H08 | 745 | 746,28 |
| H09 | 699 | 700,29 |
| H10 | 1819 | 1822,00 |
| H11 | 568 | 570,57 |
| H12 | desconhecida | 432,88 (parcial) |
 
H12: caminhadas externas 6+426 m informadas; transferência interna sem distância nem polilinha. Soma parcial não é total. Fonte de rota externa ou inspeção autorizada necessária para validação independente. H08 margem de baldeação continua condicionada ao tempo de caminhada informado e frequência. Nenhuma regra tarifária alterada.
 
Reprodução: `python -m backend.tests.homologacao.conferir_caminhadas github-actions-artifact-16078169170.zip --saida auditoria-caminhadas-pessoa2.json`. Adicionados utilitário e quatro testes; CI da nova versão pendente. Não afirmar homologação integral, não importar feeds nem fazer merge/deploy.
