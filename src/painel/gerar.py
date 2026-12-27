"""Gera a página do painel: as previsões de amanhã, e as passadas comparadas com os preços reais."""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

from src.config import ALVO, FUSO, PAGINA, PREVISOES, REAIS

CORES = {"v1": "#1f77b4", "v2": "#ff7f0e", ALVO: "#333333"}
URL_REPOSITORIO = "https://github.com/TiagoRuhle/Previsao_preco_da_eletricidade_PT_ES"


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


def grafico_amanha(juntas: pd.DataFrame, dia: pd.Timestamp) -> go.Figure:
    """As previsões das duas versões para `dia`, hora a hora (em hora de Madrid)."""
    fim = dia + pd.DateOffset(days=1)
    do_dia = juntas[(juntas["time"] >= dia) & (juntas["time"] < fim)]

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
        title=f"Previsões para {dia.date()}",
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


def pagina(juntas: pd.DataFrame) -> str:
    """O HTML da página: as previsões do último dia previsto, o erro, e os últimos dias."""
    dia = juntas["time"].max().tz_convert(FUSO).normalize()  # o último dia previsto
    amanha = grafico_amanha(juntas, dia).to_html(full_html=False, include_plotlyjs="cdn")

    com_preco = juntas.dropna(subset=[ALVO])
    if com_preco.empty:
        passado = "<p>Ainda não há preços reais para comparar.</p>"
        erro = ""
    else:
        passado = grafico_passado(juntas).to_html(full_html=False, include_plotlyjs=False)
        mae = erro_por_versao(juntas)
        n_dias = com_preco["time"].dt.tz_convert(FUSO).dt.date.nunique()
        erro = (
            f"<p>Erro médio (MAE) desde o início, em {n_dias} dias: "
            f"v1 {mae['v1']:.1f} €/MWh, v2 {mae['v2']:.1f} €/MWh.</p>"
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
    PAGINA.write_text(pagina(juntas), encoding="utf-8")
    print(f"Página escrita em {PAGINA}")
