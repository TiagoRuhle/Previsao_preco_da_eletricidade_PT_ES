import pandas as pd


def cortar_periodo(dados, inicio: pd.Timestamp, fim: pd.Timestamp):
    """Fica só com as linhas em [inicio, fim): inclui o início, exclui o fim."""
    dados = dados[(dados.index >= inicio) & (dados.index < fim)]
    return dados


def para_horario_utc(dados):
    """Converte o índice para UTC e agrega por hora (média dos períodos de 15 minutos)."""
    dados = dados.tz_convert("UTC")
    dados = dados.resample("h").mean()
    return dados
