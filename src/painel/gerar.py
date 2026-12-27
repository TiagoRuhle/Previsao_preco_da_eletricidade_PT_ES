"""Gera a página do painel: as previsões de amanhã, e as passadas comparadas com os preços reais."""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

from src.config import ALVO, FUSO, PAGINA, PREVISOES, REAIS

CORES = {"v1": "#1f77b4", "v2": "#ff7f0e", ALVO: "#333333"}
URL_REPOSITORIO = "https://github.com/TiagoRuhle/Previsao_preco_da_eletricidade_PT_ES"
BASELINE = "igual a ontem"


def ler_csv(caminho: Path) -> pd.DataFrame:
    """Lê um dos CSV das previsões, com as colunas de datas em UTC."""
    df = pd.read_csv(caminho)
    df["time"] = pd.to_datetime(df["time"], utc=True)
    if "feita_em" in df.columns:
        df["feita_em"] = pd.to_datetime(df["feita_em"], utc=True)
    return df


def juntar(previsoes: pd.DataFrame, reais: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por hora e versão, com o previsto e o preço real (em falta se ainda não saiu)."""
    return previsoes.merge(reais, on="time", how="left")


def erro_por_versao(juntas: pd.DataFrame) -> pd.Series:
    """O erro absoluto médio (MAE) de cada versão, só nas horas com preço real."""
    com_preco = juntas.dropna(subset=[ALVO])
    erro = (com_preco["previsto"] - com_preco[ALVO]).abs()
    return erro.groupby(com_preco["versao"]).mean()


def com_baseline(juntas: pd.DataFrame) -> pd.DataFrame:
    """Acrescenta a coluna `ontem`: o preço real da mesma hora, 24 horas antes
    (a previsão da regra "igual a ontem"). Fica em falta se esse preço não for conhecido."""
    precos = juntas[["time", ALVO]].drop_duplicates("time").dropna()
    ontem = precos.assign(time=precos["time"] + pd.Timedelta(hours=24))
    ontem = ontem.rename(columns={ALVO: "ontem"})
    return juntas.merge(ontem, on="time", how="left")


def erros_comparados(juntas: pd.DataFrame) -> tuple[pd.Series, int]:
    """O MAE da v1, da v2 e do "igual a ontem", nas mesmas horas: as que têm preço real e
    baseline. Devolve também o número de dias dessas horas."""
    avaliaveis = com_baseline(juntas).dropna(subset=[ALVO, "ontem"])
    mae = erro_por_versao(avaliaveis)
    horas = avaliaveis.drop_duplicates("time")
    mae[BASELINE] = (horas["ontem"] - horas[ALVO]).abs().mean()
    n_dias = horas["time"].dt.tz_convert(FUSO).dt.date.nunique()
    return mae, n_dias


def linhas_do_dia(juntas: pd.DataFrame, dia: pd.Timestamp) -> pd.DataFrame:
    """As linhas de `juntas` com horas de `dia` (um dia de Madrid)."""
    fim = dia + pd.DateOffset(days=1)
    return juntas[(juntas["time"] >= dia) & (juntas["time"] < fim)]


def grafico_amanha(juntas: pd.DataFrame, dia: pd.Timestamp) -> go.Figure:
    """As previsões das duas versões para `dia`, hora a hora (em hora de Madrid)."""
    do_dia = linhas_do_dia(juntas, dia)

    fig = go.Figure()
    for versao, linhas in do_dia.groupby("versao"):
        fig.add_scatter(
            x=linhas["time"].dt.tz_convert(FUSO),
            y=linhas["previsto"],
            name=versao,
            line={"color": CORES[versao]},
            hovertemplate="%{y:.1f} €/MWh",
        )
    fig.update_layout(
        title=f"Previsões para {dia:%d/%m/%Y}",
        yaxis_title="€/MWh",
        hovermode="x unified",
        xaxis_tickformat="%Hh",
    )
    return fig


def grafico_passado(juntas: pd.DataFrame, dias: int = 7) -> go.Figure:
    """O preço real e as previsões das duas versões, nos últimos `dias` com preço real."""
    com_preco = juntas.dropna(subset=[ALVO])
    fim = com_preco["time"].max()
    recentes = com_preco[com_preco["time"] > fim - pd.Timedelta(days=dias)]

    fig = go.Figure()
    real = recentes.drop_duplicates("time")  # cada hora aparece duas vezes (uma por versão)
    fig.add_scatter(
        x=real["time"].dt.tz_convert(FUSO),
        y=real[ALVO],
        name="real",
        line={"color": CORES[ALVO], "width": 3},
        hovertemplate="%{y:.1f} €/MWh",
    )
    for versao, linhas in recentes.groupby("versao"):
        fig.add_scatter(
            x=linhas["time"].dt.tz_convert(FUSO),
            y=linhas["previsto"],
            name=versao,
            line={"color": CORES[versao]},
            hovertemplate="%{y:.1f} €/MWh",
        )
    fig.update_layout(
        title=f"Previsto e real nos últimos {dias} dias",
        yaxis_title="€/MWh",
        hovermode="x unified",
    )
    return fig


def ler_dados(previsoes: Path, reais: Path) -> pd.DataFrame:
    """As previsões juntas com os preços reais. Funciona antes de haver algum preço real."""
    previstas = ler_csv(previsoes)
    if reais.exists():
        precos = ler_csv(reais)
    else:
        precos = pd.DataFrame(
            {"time": pd.Series(dtype="datetime64[ns, UTC]"), ALVO: pd.Series(dtype=float)}
        )
    return juntar(previstas, precos)


def pagina(juntas: pd.DataFrame, agora: pd.Timestamp) -> str:
    """O HTML da página: as previsões do último dia previsto, o erro, e os últimos dias."""
    dia = juntas["time"].max().tz_convert(FUSO).normalize()
    feita_em = linhas_do_dia(juntas, dia)["feita_em"].min()
    datas = (
        f"<p>Previsões para {dia:%d/%m/%Y}, feitas a "
        f"{feita_em.tz_convert(FUSO):%d/%m/%Y às %H:%M} (hora de Madrid). "
        f"Página atualizada a {agora.tz_convert(FUSO):%d/%m/%Y às %H:%M}.</p>"
    )
    amanha = grafico_amanha(juntas, dia).to_html(full_html=False, include_plotlyjs="cdn")

    com_preco = juntas.dropna(subset=[ALVO])
    if com_preco.empty:
        passado = "<p>Ainda não há preços reais para comparar.</p>"
        erro = ""
    else:
        passado = grafico_passado(juntas).to_html(full_html=False, include_plotlyjs=False)
        mae, n_dias = erros_comparados(juntas)
        if n_dias == 0:
            erro = (
                '<p>A comparação com o "igual a ontem" começa no segundo dia de preços reais.</p>'
            )
        else:
            erro = (
                f"<p>Erro médio (MAE) desde o início, nos mesmos {n_dias} dias: "
                f"v1 {mae['v1']:.1f} €/MWh, v2 {mae['v2']:.1f} €/MWh, "
                f'"igual a ontem" {mae[BASELINE]:.1f} €/MWh.</p>'
            )

    return f"""<!DOCTYPE html>
<html lang="pt">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Previsão do preço da eletricidade em Portugal</title>
  <style>
    body {{ font-family: system-ui, sans-serif; max-width: 1100px; margin: 0 auto; padding: 1rem; }}
  </style>
</head>
<body>
  <h1>Previsão do preço da eletricidade em Portugal</h1>
  <p>Previsões do preço de cada hora do dia seguinte no mercado ibérico (MIBEL), feitas todos os
  dias antes das 11h de Madrid e guardadas no Git antes de os preços serem conhecidos.</p>
  {datas}
  {amanha}
  {erro}
  {passado}
  <p><a href="{URL_REPOSITORIO}">Código, dados e metodologia no GitHub</a></p>
</body>
</html>
"""


if __name__ == "__main__":
    juntas = ler_dados(PREVISOES, REAIS)
    PAGINA.parent.mkdir(parents=True, exist_ok=True)
    PAGINA.write_text(pagina(juntas, pd.Timestamp.now(tz="UTC")), encoding="utf-8")
    print(f"Página escrita em {PAGINA}")
