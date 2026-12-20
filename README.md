# Previsão do preço da eletricidade em Portugal

![CI](https://github.com/TiagoRuhle/Previsao_preco_da_eletricidade_PT_ES/actions/workflows/ci.yml/badge.svg)

Previsão do preço horário da eletricidade no mercado diário ibérico (MIBEL) para o dia
seguinte, e análise dos fatores que o fazem variar: vento, sol, temperatura, chuva e calendário.

> **Versão 1:** no teste (dezembro de 2025 a dezembro de 2026), o modelo erra em média
> **20,2 €/MWh**, contra 22,4 da regra "o preço de amanhã é igual ao de hoje" (melhoria de
> **9,8%**). Em 2026 o mercado mudou de regime, com preços que triplicaram.
>
> **Versão 2:** treinada desde 2021, para ver a crise de 2022, baixa o erro em 2026 para
> **18,9 €/MWh** (melhoria de 15,5%). Como 2026 já foi usado para a escolher, este número é de
> validação: o teste da versão 2 serão as previsões guardadas a partir de 2027.

## Objetivo

Prever, todos os dias até às 11h de Madrid (10h de Lisboa), antes do fecho do mercado diário
ao meio-dia de Madrid, o preço de cada hora do dia seguinte, com um erro claramente menor do
que regras simples como "igual a ontem".

Perguntas a responder:

1. Quanto desce o preço com mais produção eólica e solar?
2. Em que horas e meses aparecem preços perto de zero ou negativos?
3. Que peso têm a temperatura, o dia da semana, os feriados e a chuva?
4. Como mudou o mercado antes, durante e depois da crise energética de 2022?
5. O modelo bate a regra "o preço de amanhã é igual ao de hoje"?

As perguntas 1 a 4 têm resposta na [exploração](#resultados-da-exploração); a 5 nos
[resultados do modelo](#resultados). A definição completa do problema (o que se sabe às 11h
de D−1 e o que não se pode usar) está em [`docs/definicao_do_problema.md`](docs/definicao_do_problema.md).

## Estado

- [x] Ingestão: meteorologia real e prevista (Open-Meteo), feriados, preços e consumo
  previsto (ENTSO-E)
- [x] Validação dos dados do mercado
- [x] Tabela horária com todas as fontes juntas
- [x] Análise exploratória
- [x] Baselines, regressão linear e LightGBM, com validação mensal
- [x] Experiências, afinação e análise dos erros
- [x] Meteorologia prevista em vez da real (sem leakage)
- [x] Avaliação final no teste (versão 1)
- [x] Versão 2: treino desde 2021, com a crise de 2022
- [ ] Previsões a 2 e 3 dias
- [ ] Execução diária automática e dashboard

## Resultados

### Validação (janeiro a novembro de 2025)

Todas as decisões do modelo foram tomadas com estes números. A validação treina um modelo
por mês, com todas as horas anteriores, e prevê esse mês.

| Modelo | MAE (€/MWh) | Melhoria sobre "igual a ontem" | Notebook |
|---|---|---|---|
| Igual à semana passada | 29,31 | −46% | 05 |
| Média das últimas 4 semanas | 26,55 | −33% | 05 |
| **Igual a ontem** (baseline) | **20,02** | — | 05 |
| Regressão linear | 17,69 | 11,7% | 06 |
| LightGBM, parâmetros de fábrica | 16,29 | 18,6% | 07 |
| + treino desde 2023 e 12 features | 15,82 | 21,0% | 08 |
| + hiperparâmetros afinados | 15,64 | 21,9% | 09 |
| **+ meteorologia prevista, treino desde 18/2/2024** | **15,28** | **23,7%** | 12 |

As quatro linhas do LightGBM antes da última usavam a meteorologia **real** do dia previsto,
que não se conhece às 11h de D−1 (o leakage deliberado da primeira versão). Só a última é
honesta.

### Teste (dezembro de 2025 a 11 de dezembro de 2026)

Avaliado **uma só vez**, com as regras escritas antes de correr
([notebook 14](notebooks/14_avaliacao_final.ipynb)). O modelo não foi mudado depois.

| | LightGBM | Igual a ontem |
|---|---|---|
| MAE (€/MWh) | **20,22** | 22,41 |
| RMSE (€/MWh) | 28,92 | 36,44 |
| Melhoria | **9,8%** | — |
| Bias (real − previsto) | +2,6 | — |

**O modelo ganha ao "igual a ontem" em 11 dos 13 meses**, mas a vantagem é menos de metade da
validação. A razão está nos dados de 2026:

- **O mercado mudou de regime.** O preço médio passou de 70 €/MWh em junho para 169 em
  outubro e novembro, e 220 nos primeiros dias de dezembro. O treino nunca tinha visto
  preços assim.
- **O gás explica parte da subida.** O preço do gás no MIBGAS passou de 45 para 88 €/MWh
  entre junho e novembro. Não explica dezembro, em que o gás desceu e a eletricidade subiu.
- **As árvores não extrapolam.** Com preços acima de tudo o que viram, o modelo fica preso
  nos valores que conhece e subestima (bias de +6 a +20 €/MWh entre julho e novembro).
- **Os dois meses em que perde são os extremos**: fevereiro de 2026 (média de 10,6 €/MWh) e
  dezembro de 2026 (220 €/MWh). Nos dois casos, o "igual a ontem" segue o novo nível de
  imediato.

A lição principal: **a validação só testa futuros parecidos com o passado.** 2025 foi um ano
calmo, e nele as features que mudam devagar (o mês, a chuva acumulada, o preço do gás) só
serviam para o modelo decorar períodos. Num ano em que o nível do mercado muda, são
exatamente essas que podiam ajudar. É a hipótese da versão 2.

### Versão 2 (validação em 2026)

O teste da versão 1 mostrou que o modelo não acompanhava os preços altos de 2026: nunca os
tinha visto no treino. A versão 2 treina desde 2021, com a crise de 2022
([notebook 15](notebooks/15_versao_2.ipynb)). Como não há previsões meteorológicas guardadas
antes de 2024, treina com a meteorologia real e prevê com a prevista.

| Modelo, em 2026 | MAE (€/MWh) | Melhoria sobre "igual a ontem" |
|---|---|---|
| Versão 1 (treino desde 2024) | 20,22 | 9,8% |
| Treino desde 2023 | 20,56 | 8,2% |
| **Versão 2 (treino desde 2021)** | **18,92** | **15,5%** |
| + o preço do gás | 18,90 | 15,7% |
| + o gás e uma marca do mecanismo ibérico | 18,77 | 16,2% |

- **O ganho está nos meses caros**: entre julho e novembro, o bias passa de +6 a +20 €/MWh
  para perto de zero. Nos meses calmos, a versão 2 é ligeiramente pior (cerca de 1 €/MWh).
- **O gás e o mecanismo não entram**: melhoram menos de 0,2 €/MWh, de forma instável de mês
  para mês, e o gás obrigaria a automatizar a descarga do MIBGAS.
- **Estes números são de validação**: 2026 já tinha sido usado como teste da versão 1. O
  teste da versão 2 serão as previsões guardadas pela execução diária, a partir de 2027.

### O que o modelo ainda não resolve

Da [análise dos erros](notebooks/10_analise_erros.ipynb):

- **As previsões são "encolhidas" para o meio**: abaixo de 25 €/MWh o modelo prevê alto, e
  acima de 150 prevê baixo.
- **O erro concentra-se nas mudanças bruscas**: nos dias em que o preço fica a ±15 €/MWh do
  de ontem, o MAE é 13; nos dias em que cai mais de 40, é 33. São sobretudo frentes de vento
  que a previsão meteorológica não viu.

## O modelo

**LightGBM**, retreinado todos os meses com as horas desde 18 de fevereiro de 2024, com
`learning_rate=0.05` e 200 árvores (os outros hiperparâmetros nos valores de fábrica).

As 12 features, todas conhecidas às 11h de D−1:

| Grupo | Features |
|---|---|
| Calendário | Hora (Madrid), dia da semana, feriado em Espanha |
| Preços passados | O preço da mesma hora há 24, 48 e 168 horas; a média do dia anterior e dos 7 dias anteriores |
| Consumo | A previsão de consumo de Espanha (ENTSO-E) |
| Meteorologia prevista | Vento a 100 m, radiação solar e temperatura: a média de 7 pontos, previstas 48 horas antes |

As features mais necessárias, medidas tirando uma de cada vez
([notebook 08](notebooks/08_experiencias.ipynb)), são o **vento** e o **dia da semana**: o
preço de ontem não sabe se amanhã vai ventar, nem se é domingo.

### Experiências que não entraram no modelo

| Ideia | MAE | Porque não entrou |
|---|---|---|
| Treino só desde 2024 (com a meteorologia real) | 16,75 | Poucos dados |
| Com o mês | +0,17 | O modelo decorava cada mês (só os via duas vezes) |
| Com a chuva acumulada de 30 ou 90 dias | 16,40 / 16,59 | O mesmo problema: muda devagar demais |
| Amostragem de linhas ou features | 15,59 (média de 4 sementes) | O ganho era sorte da semente |
| Correção com o bias dos últimos dias | 15,28 a 17,51 | O erro de cada dia é sobretudo surpresa, e não se repete |
| Mudança do vento em relação a ontem | 15,35 | O modelo já tinha essa informação |
| Preço do gás (MIBGAS) | 15,55 | Com um treino curto e calmo, decorava períodos |

## Resultados da exploração

Análise completa nos notebooks `03_exploracao_precos` e `04_fatores_do_preco`.

### O que mexe no preço

| Fator | Efeito no preço | Como foi medido |
|---|---|---|
| Vento | ~43 €/MWh | Do decil 4 para o 10 de vento |
| Sol | ~37 €/MWh | Às 14h, do dia mais nublado para o mais limpo |
| Feriado em PT e ES | ~29 €/MWh | Contra dias úteis do mesmo ano, mês e hora |
| Domingo | ~23 €/MWh | Contra dias úteis, à mesma hora |
| Temperatura | ~6–14 €/MWh | ±3 °C em relação à média do mês |
| Feriado só em Portugal | ~0 €/MWh | Portugal pesa pouco no mercado ibérico |

### Principais conclusões

- **O dia tem a forma de uma "curva do pato"**: o preço é mínimo às 14–15h de Madrid (sol
  máximo) e máximo às 20–21h. O meio-dia passou de 80% do preço do fim da tarde em 2021
  para 20% em 2026, com o crescimento da potência solar instalada.
- **A primavera é a estação mais barata** em todos os anos exceto 2022. Não há uma estação
  sempre mais cara, mas os meses mais caros de cada ano são quase sempre de inverno.
- **Os preços negativos só aparecem desde abril de 2024** e estão a ficar mais frequentes:
  196 horas em 2024, 200 em 2025 e 636 em 2026.
- **O efeito do vento não é linear**: é quase nulo com vento fraco e acelera acima dos
  25 km/h.
- **O efeito do sol é maior no inverno**, quando substitui centrais a gás, do que na
  primavera, quando o preço já é baixo.
- **A temperatura atua através do consumo**, com uma forma de U (mínimo por volta dos 18 °C).
- **O mercado mudou de regime várias vezes**: a crise do gás triplicou o preço médio, e o
  mecanismo ibérico (junho de 2022 a dezembro de 2023) baixou-o para perto do nível atual.

### Lições de método

- **Comparar só situações iguais.** Comparando todas as horas, metade do "efeito do sol" era
  a diferença entre o dia e a noite. Comparando com todos os dias úteis do ano, os feriados
  só em Espanha pareciam 27 €/MWh mais caros; com o mesmo ano, mês e hora, ficam 6 €/MWh
  mais baratos.
- **Olhar ano a ano antes de concluir.** O "outono mais caro" da média vinha quase todo de
  2021 e 2026.

## Fontes de dados

| Fonte | O que dá | Acesso |
|---|---|---|
| [ENTSO-E Transparency](https://transparency.entsoe.eu) | Preços do mercado diário e previsão de consumo de PT e ES | Token gratuito |
| [Open-Meteo, arquivo](https://open-meteo.com/en/docs/historical-weather-api) | Meteorologia real: temperatura, vento a 100 m, radiação solar, precipitação | Sem registo |
| [Open-Meteo, Previous Runs](https://open-meteo.com/en/docs/previous-runs-api) | As previsões meteorológicas tal como foram feitas (completas desde 17/2/2024) | Sem registo |
| [holidays](https://pypi.org/project/holidays/) | Feriados nacionais de PT e ES | Biblioteca Python |
| [MIBGAS](https://www.mibgas.es) | Preço diário do gás (só nas experiências, descarregado à mão) | CSV anual |

## Estrutura

```
src/
  config.py     constantes partilhadas: o fuso de Madrid, o alvo e os caminhos dos dados
  ingest/       descarregar os dados, um ficheiro por fonte
  validation/   validar os dados descarregados
  features/     o calendário, a tabela horária e as features do modelo
  models/       a divisão dos dados, as métricas, as baselines, os modelos e a validação
tests/          os mesmos subdiretórios de src/, com os testes de cada ficheiro
notebooks/      a exploração (01 a 04) e o modelo (05 a 14), por ordem
docs/           a definição do problema
data/           dados descarregados e processados (fora do Git)
```

As pastas têm o nome da etapa do pipeline (em inglês) e os ficheiros o nome do conteúdo
(em português): `ingest/mercado.py` descarrega os dados do mercado, `validation/mercado.py`
valida-os.

## Instalação

Requer Python 3.11.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux / macOS
pip install -r requirements-dev.txt
```

Para descarregar os dados do mercado é preciso um token gratuito da
[ENTSO-E](https://transparency.entsoe.eu), guardado num ficheiro `.env` na raiz:

```
ENTSOE_API_KEY=o_teu_token
```

## Utilização

Os comandos correm a partir da raiz do projeto, por esta ordem:

```bash
python -m src.ingest.meteo                # meteorologia real (só descarrega o que falta)
python -m src.ingest.meteo_prevista       # meteorologia prevista
python -m src.ingest.feriados             # feriados
python -m src.features.calendario         # tabela de calendário
python -m src.ingest.mercado              # preços e consumo previsto (precisa do token)
python -m src.validation.mercado          # validação dos dados do mercado
python -m src.features.tabela_horario     # tabela horária com todas as fontes
python -m src.features.modelo             # as features (com a meteorologia real e a prevista)
python -m src.models.arvores              # o modelo final na validação, contra "igual a ontem"
```

Depois de cada descarga da meteorologia, é preciso reconstruir as tabelas: o Open-Meteo
revê os dados do ano corrente.

## Testes e qualidade

```bash
pytest -v
ruff check .
ruff format --check .
```

A CI corre os três comandos a cada push.

## Decisões

### Dados

- **Tudo em UTC, com o dia definido pela hora de Madrid.** As horas são guardadas em UTC,
  o que evita os problemas das mudanças de hora (dias de 23 e 25 horas). Mas o "dia" do
  projeto é o dia do mercado ibérico, que funciona na hora da Europa Central (a de Madrid):
  o fecho do mercado diário é às 12h00 CET. Por isso, os períodos são definidos em hora de
  Madrid e só depois convertidos para UTC: o dia 1 de janeiro começa às 23:00 UTC de 31 de
  dezembro. Confirmado com os dados da ENTSO-E (ver `notebooks/02_verificacao_entsoe.ipynb`).
- **Radiação solar e precipitação.** No Open-Meteo, o valor de cada hora é a média da hora
  anterior. Por isso, são deslocadas uma hora para trás ao juntar ao mercado. A meteorologia
  prevista usa a mesma convenção (verificado no notebook 11).
- **Pontos meteorológicos.** Sete pontos em PT e ES, escolhidos para representar consumo
  (Lisboa, Porto, Madrid), solar (Beja, Sevilha) e eólica (Viseu, Saragoça), e o modelo usa
  a média dos sete. É um ponto de partida: o ponto de Viseu, na cidade, tem pouco vento,
  porque os parques eólicos estão nas serras. Escolher os pontos pela produção eólica e
  solar real fica como melhoria futura.
- **Feriados só nacionais.** Os feriados regionais espanhóis afetam uma parte pequena do
  consumo ibérico. Em Espanha, um feriado nacional que calha ao domingo não conta como
  nacional; em Portugal, conta.
- **Preços de 15 minutos.** Desde outubro de 2025, o mercado diário funciona em períodos
  de 15 minutos. Os preços são agregados por hora com a média dos quatro períodos, para
  ficarem alinhados com a meteorologia e a previsão de consumo, que continuam horárias.
- **Intervalos semiabertos.** Cada pedido à ENTSO-E é cortado para `[início, fim)`: inclui
  o início e exclui o fim. A API devolve por vezes a primeira hora do período seguinte, o
  que duplicaria horas entre meses. O corte é feito **antes** de agregar por hora.
- **Pedidos resilientes.** A API da ENTSO-E falha de vez em quando com erros do servidor
  (5xx). Esses pedidos são repetidos até 4 vezes, com esperas de 10, 20 e 40 segundos.
  Erros do pedido (4xx, como um token inválido) param logo, porque repetir não ajuda.
- **Buracos na previsão de consumo.** A previsão de consumo espanhola não tem valor para
  2022-10-30 00:00 UTC, a primeira das duas "02:00" de Madrid na mudança para a hora de
  inverno. Os dados brutos ficam como vieram; na tabela horária, os buracos de uma só hora
  são preenchidos com a média das horas vizinhas, e os maiores ficam em falta.

### Modelo

- **Sem leakage.** Cada feature só usa o que se sabe às 11h de D−1. Os preços passados só
  podem vir de dias anteriores a D: no dia da mudança para a hora de inverno (25 horas), a
  última hora menos 24 horas cai no próprio dia, e fica em falta. Um teste altera os preços
  do dia previsto e verifica que nenhuma feature desse dia muda.
- **Meteorologia prevista, e não real.** A previsão feita 48 horas antes é a única sempre
  disponível às 11h de D−1. E é **melhor** do que a real (15,28 contra 15,57 com a mesma
  janela de treino): o mercado decide com base nas previsões, não no tempo que acaba por
  fazer.
- **Validação mensal "para a frente".** Cada mês é previsto por um modelo treinado só com o
  que vem antes. A validação cruzada normal (k-fold) treinaria com o futuro.
- **Um teste, usado uma só vez.** Os dados desde dezembro de 2025 só foram usados no fim,
  com as regras escritas antes de correr. O resultado ficou como foi.
- **Melhorias só quando são claras.** Com muitas experiências na mesma validação, a melhor
  é quase sempre otimista (a "maldição do vencedor"). Por isso, as mudanças só entraram com
  ganhos acima de 0,2 €/MWh ou com uma boa explicação, e os resultados com sorteio foram
  verificados com várias sementes.

## Próximos passos

- **Previsões a 2 e 3 dias**, com as previsões meteorológicas feitas com mais antecedência.
- **Execução diária automática** e um dashboard com as previsões e os erros.