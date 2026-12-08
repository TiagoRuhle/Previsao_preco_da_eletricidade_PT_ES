# Previsão do preço da eletricidade em Portugal

![CI](https://github.com/TiagoRuhle/Previsao_preco_da_eletricidade_PT_ES/actions/workflows/ci.yml/badge.svg)

Previsão do preço horário da eletricidade no mercado diário ibérico (MIBEL) para o dia
seguinte, e análise dos fatores que o fazem variar: vento, sol, temperatura, chuva e calendário.

> 🚧 **Em desenvolvimento.** Fase atual: ingestão de dados.

## Objetivo

Prever, todos os dias até às 11h (hora de Lisboa), o preço de cada hora do dia seguinte,
com um erro claramente menor do que regras simples como "igual a ontem".

Perguntas a responder:

1. Quanto desce o preço com mais produção eólica e solar?
2. Em que horas e meses aparecem preços perto de zero ou negativos?
3. Que peso têm a temperatura, o dia da semana, os feriados e a chuva?
4. Como mudou o mercado antes, durante e depois da crise energética de 2022?
5. O modelo bate a regra "o preço de amanhã é igual ao de hoje"?

## Estado

- [x] Meteorologia horária (Open-Meteo), 2021 até hoje
- [x] Feriados nacionais de Portugal e Espanha
- [x] Tabela de calendário horária (hora local de PT e ES, feriados)
- [x] Preços e previsão de consumo (ENTSO-E), 2021 até hoje
- [x] Testes automáticos e CI
- [ ] Validação dos dados
- [ ] Tabela horária com todas as fontes juntas
- [ ] Análise exploratória
- [ ] Modelo de previsão
- [ ] Execução diária automática e dashboard

## Fontes de dados

| Fonte | O que dá | Acesso |
|---|---|---|
| [ENTSO-E Transparency](https://transparency.entsoe.eu) | Preços do mercado diário, previsão de consumo, produção real | Token gratuito |
| [Open-Meteo](https://open-meteo.com) | Temperatura, vento a 100 m, radiação solar, precipitação | Sem registo |
| [holidays](https://pypi.org/project/holidays/) | Feriados nacionais de PT e ES | Biblioteca Python |

## Estrutura

```
src/
  ingest/       descarregar os dados, um ficheiro por fonte
  features/     preparar features (por exemplo, o calendário)
  validation/   validar os dados descarregados
tests/          os mesmos subdiretórios de src/, com os testes de cada ficheiro
notebooks/      exploração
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

```bash
python src/ingest/meteo.py          # meteorologia (só descarrega o que falta)
python src/ingest/feriados.py       # feriados
python src/features/calendario.py   # tabela de calendário
python src/ingest/mercado.py        # preços e consumo previsto (precisa de ENTSOE_API_KEY no .env)
```

## Testes e qualidade

```bash
pytest -v
ruff check .
ruff format --check .
```

A CI corre os três comandos a cada push.

## Decisões

- **Tudo em UTC, com o dia definido pela hora de Madrid.** As horas são guardadas em UTC,
  o que evita os problemas das mudanças de hora (dias de 23 e 25 horas). Mas o "dia" do
  projeto é o dia do mercado ibérico, que funciona na hora da Europa Central (a de Madrid):
  o fecho do mercado diário é às 12h00 CET. Por isso, os períodos são definidos em hora de
  Madrid e só depois convertidos para UTC: o dia 1 de janeiro começa às 23:00 UTC de 31 de
  dezembro. Se fossem definidos em UTC, o primeiro dia de Espanha ficava com 23 horas.
  As horas locais de Portugal e de Espanha ficam como colunas, usadas para os feriados.
  Confirmado com os dados da ENTSO-E (ver `notebooks/02_verificacao_entsoe.ipynb`).
- **Radiação solar.** No Open-Meteo, o valor de cada hora é a média da hora anterior.
  Isto tem de ser alinhado com a convenção dos preços quando as fontes forem juntas.
- **Pontos meteorológicos.** A versão atual usa sete pontos em PT e ES, escolhidos para
  representar consumo (Lisboa, Porto, Madrid), solar (Beja, Sevilha) e eólica (Viseu,
  Saragoça). É um ponto de partida: o ponto de Viseu, na cidade, revelou pouco vento,
  porque os parques eólicos estão nas serras. Com os dados da ENTSO-E, a escolha vai
  passar a ser guiada pelos dados:

  1. descarregar a meteorologia de 20 a 40 pontos candidatos na Península;
  2. comparar o vento e a radiação de cada ponto com a produção eólica e solar real;
  3. ficar com os pontos que melhor acompanham a produção.

  Em vez de usar os pontos diretamente, o modelo vai receber poucos **índices** que os
  resumem (vento PT, vento ES, solar PT, solar ES e temperatura ponderada pela população),
  para evitar dezenas de colunas quase iguais e manter o modelo interpretável.
- **Feriados só nacionais.** Os feriados regionais espanhóis afetam uma parte pequena do
  consumo ibérico. Em Espanha, um feriado nacional que calha ao domingo não conta como
  nacional; em Portugal, conta.
- **Leakage meteorológico.** A primeira versão do modelo usa a meteorologia *real*, o que
  o faz parecer melhor do que seria na prática. Numa segunda fase, o modelo vai ser treinado
  com previsões feitas dois dias antes (Previous Runs API do Open-Meteo) e os dois erros
  vão ser comparados.
- **Preços de 15 minutos.** Desde outubro de 2025, o mercado diário funciona em períodos
  de 15 minutos. Os preços são agregados por hora com a média dos quatro períodos, para
  ficarem alinhados com a meteorologia e a previsão de consumo, que continuam horárias.
- **Intervalos semiabertos.** Cada pedido à ENTSO-E é cortado para `[início, fim)`: inclui
  o início e exclui o fim. A API devolve por vezes a primeira hora do período seguinte, o
  que duplicaria horas entre meses. O corte é feito **antes** de agregar por hora, para essa
  hora a mais não dar origem a uma média incompleta.
- **Pedidos resilientes.** A API da ENTSO-E falha de vez em quando com erros do servidor
  (5xx). Esses pedidos são repetidos até 4 vezes, com esperas de 10, 20 e 40 segundos.
  Erros do pedido (4xx, como um token inválido) param logo, porque repetir não ajuda.
  - **Buracos na previsão de consumo.** A previsão de consumo espanhola não tem valor para
  2022-10-30 00:00 UTC, a primeira das duas "02:00" de Madrid na mudança para a hora de
  inverno. É uma falha da fonte: o preço dessa hora existe, e o consumo de Portugal também.
  Os dados brutos ficam como vieram; na tabela horária, os buracos de uma só hora são
  preenchidos por interpolação, e os maiores ficam em falta.