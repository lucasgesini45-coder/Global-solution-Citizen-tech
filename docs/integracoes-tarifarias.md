# Integrações tarifárias verificadas — Pessoa 2

Verificação em 07/12/2026. Revisão local em 31/12/2026, não vencimento oficial. TOP: uma transferência ônibus intermunicipal/trilhos em até 3 horas, em ambos os sentidos; desconto geral de R$ 1,50 no segundo modal. Fontes: [TOP 2026](https://ajuda.boradetop.com.br/hc/pt-br/articles/44920843917211), [Metrô](https://www.metro.sp.gov.br/sua-viagem/bilhetes-cartoes/), [STM 50/2014](https://www.emtu.sp.gov.br/Sistemas/legislacao/categorias/transporte%20metropolitano/2014_res50.htm), [ARTESP](https://www.artesp.sp.gov.br/artesp/setor-regulado/transporte-coletivo/transporte-metropolitano/tarifas). A resolução de 2014 documenta a janela e sentidos; o valor vigente de desconto vem do TOP 2026. Usa valores totais publicados por linha, não soma ou desconto genérico inferido.

| Linha | Comum | VT | Fonte |
|---|---:|---:|---|
| 032 | R$ 11,05 | R$ 11,57 | [Consulta](https://emtu.sp.gov.br/sistemas/linha/resultado_imp.htm?numlinha=54043) |
| 033 | R$ 10,85 | R$ 11,37 | [Consulta](https://emtu.sp.gov.br/sistemas/linha/resultado_imp.htm?numlinha=52388) |
| 056 | R$ 11,10 | R$ 11,62 | [Consulta](https://emtu.sp.gov.br/sistemas/linha/resultado_imp.htm?numlinha=52390) |
| 078 | R$ 10,30 | R$ 10,82 | [Consulta](https://emtu.sp.gov.br/sistemas/linha/resultado_imp.htm?numlinha=52473) |
| 080 | R$ 10,95 | R$ 11,47 | [Consulta](https://emtu.sp.gov.br/sistemas/linha/resultado_imp.htm?numlinha=52354) |
| 125 | R$ 10,30 | R$ 10,82 | [Consulta](https://emtu.sp.gov.br/sistemas/linha/resultado_imp.htm?numlinha=52480) |
| 125BI1 | R$ 10,30 | R$ 10,82 | [Consulta](https://emtu.sp.gov.br/sistemas/linha/resultado_imp.htm?numlinha=52481) |
| 226 | R$ 10,20 | R$ 10,72 | [Consulta](https://emtu.sp.gov.br/sistemas/linha/resultado_imp.htm?numlinha=52405) |
| 245 | R$ 10,30 | R$ 10,82 | [Consulta](https://emtu.sp.gov.br/sistemas/linha/resultado_imp.htm?numlinha=52486) |
| 322 | R$ 11,60 | R$ 12,12 | [Consulta](https://emtu.sp.gov.br/sistemas/linha/resultado_imp.htm?numlinha=52364) |
| 331 | R$ 11,75 | R$ 12,27 | [Consulta](https://emtu.sp.gov.br/sistemas/linha/resultado_imp.htm?numlinha=52463) |
| 513 | R$ 9,30 | R$ 9,82 | [Consulta](https://emtu.sp.gov.br/sistemas/linha/resultado_imp.htm?numlinha=52408) |
| 551 | R$ 9,30 | R$ 9,82 | [Consulta](https://emtu.sp.gov.br/sistemas/linha/resultado_imp.htm?numlinha=52399) |
| 558 | R$ 9,30 | R$ 9,82 | [Consulta](https://emtu.sp.gov.br/sistemas/linha/resultado_imp.htm?numlinha=51491) |
| 563 | R$ 9,30 | R$ 9,82 | [Consulta](https://emtu.sp.gov.br/sistemas/linha/resultado_imp.htm?numlinha=51492) |

Integrações especiais Linha 5: 245 Campo Limpo (R$ 6,40 / R$ 6,92); 551, 558, 563 Capão Redondo (R$ 5,40 / R$ 5,92). Exibir referência condicionada, pois o provedor não confirma validação ou terminal. Para 056 e 513, condições especiais pendentes; sem confirmação do total na Linha 5. ARTESP 226 + linhas SPTrans listadas na consulta oficial: referência R$ 6,30 / R$ 6,82 com TDI; exige dois cartões e validação. [Procedimento TOP](https://ajuda.boradetop.com.br/hc/pt-br/articles/21329668341915); a ARTESP informou manutenção do benefício na mudança para Varginha em abril de 2026. Não confirmar total quando o uso do TDI não for comprovado. ARTESP + ARTESP e outras linhas/serviços/seções ainda sem regra de cálculo. Transferências em Brás, Luz, Barra Funda e Tamanduateí: apresentar referência de uma tarifa se não sair da área paga; o roteador não comprova essa condição. Não aplicar desconto em três ou mais embarques metropolitanos/ferroviários. A classificação econômica continua excluindo totais nulos. TOP unitário ferroviário e Bilhete Único comum/VT com trilhos primeiro suportados.

Testes: python -m pytest backend/tests/rotas/test_integracoes_artesp.py -v. O catálogo é estático; não comprova débito real nem créditos anteriores.
