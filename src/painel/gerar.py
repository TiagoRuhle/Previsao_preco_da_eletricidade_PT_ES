"""Gera a página do painel: as previsões de amanhã, e as passadas comparadas com os preços reais."""

import pandas as pd

from src.config import ALVO


def ler_csv(caminho) -> pd.DataFrame:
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
