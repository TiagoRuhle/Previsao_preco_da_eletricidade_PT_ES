# Definição do problema

## O que se prevê
- O preço de Portugal em cada uma das 24 horas do dia D, em €/MWh, por hora (os preços de
  15 minutos são agregados).

## Quando é feita a previsão
- No dia D−1, às 11h de Madrid (10h de Lisboa), uma hora antes do fecho do mercado diário
  (12h de Madrid).

## Informação disponível no momento da previsão
| Informação | Disponível? | Justificação |
|---|---|---|
| Calendário do dia D (hora, dia da semana, feriados) | Sim | É fixo |
| Preços do dia D | **Não** | É o que se está a prever |
| Preços do dia D−1 e anteriores | Sim | Os preços de D−1 são publicados no dia D−2, por volta das 13h |
| Previsão de consumo para o dia D | Sim | Publicada até 2 horas antes do fecho, ou seja, até às 10h de Madrid |
| Meteorologia real do dia D | **Não** | Ainda não aconteceu; só existiria a previsão do tempo |

## Regra para os preços passados
- **Só se podem usar preços dos dias anteriores ao dia D.** O que conta não é a distância
  em horas, mas se o preço pertence ao dia D.
- Por exemplo, para prever a hora 0 de D pode usar-se o preço da hora 23 de D−1; para
  prever a hora 23 de D não se pode usar o preço da hora 22 de D.
- Na prática, para a mesma hora do dia, o preço mais recente que se pode usar é o de
  24 horas antes.

## Limitações assumidas
- **Meteorologia real:** a primeira versão do modelo usa a meteorologia real do dia D, que
  não estaria disponível. É leakage deliberado, medido mais tarde com as previsões
  meteorológicas.
- **Atraso do arquivo do Open-Meteo:** num sistema diário, a meteorologia teria de vir da
  API de previsão, porque o arquivo só tem os dados cerca de 7 dias depois.
- **Hora de publicação da previsão de consumo:** assume-se que está disponível às 10h de
  Madrid, como diz a regulamentação, sem verificação dia a dia.

## Extensão: previsão a 2 e 3 dias
- A previsão continua a ser feita às 11h de Madrid de D−1, para três horizontes: o dia D
  (horizonte 1), o dia D+1 (horizonte 2) e o dia D+2 (horizonte 3).
- **Preços passados:** só os de dias anteriores ao dia previsto que já tenham sido
  publicados. À mesma hora, o preço mais recente fica a 24, 48 e 72 horas de distância.
- **Previsão de consumo:** a da ENTSO-E só existe para o dia seguinte. Nos horizontes 2 e 3,
  o modelo apoia-se no calendário e na temperatura prevista.
- **Meteorologia:** previsões feitas com 1, 2 e 3 dias de antecedência.
- **Abordagem direta:** um modelo para cada horizonte, cada um só com a informação
  disponível para o seu horizonte.
- **Resultado esperado:** o erro aumenta com o horizonte. O objetivo é medir quanto.

## Divisão dos dados

| Período | Papel |
|---|---|
| 2021-01 → 2024-12 | Só treino |
| 2025-01 → 2025-11 | Validação, mês a mês (o treino de cada mês usa tudo o que vem antes) |
| 2025-12 → fim dos dados | Teste: usado uma única vez, para avaliar o modelo final |

- **A divisão é cronológica**, pela hora de Madrid: nunca há dados do futuro no treino.
- **O teste tem 12 meses**, para cobrir todas as estações, incluindo a primavera, com os
  preços negativos.
- **O teste só se usa no fim.** Todas as escolhas (features, modelo, parâmetros) são feitas
  com a validação.

## Métricas

- **MAE** (erro absoluto médio, em €/MWh): a métrica principal.
- **RMSE** (em €/MWh): para ver se há erros muito grandes.
- **Melhoria em relação à baseline**: `1 − MAE do modelo / MAE da baseline`. O objetivo é
  pelo menos 20%.
- **MAE por grupo**: por hora do dia, por mês e nas horas de preço negativo.
- **Não se usa o erro percentual (MAPE)**: com preços perto de zero ou negativos, dá valores
  absurdos (um erro de 5 €/MWh num preço de 0,5 €/MWh dá 1 000%).
- **Valores em falta param o cálculo**, em vez de serem ignorados: assim, todos os modelos
  são comparados exatamente nas mesmas horas.