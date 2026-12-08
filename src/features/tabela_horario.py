import pandas as pd


def meteo_largo(meteo: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por hora, com uma coluna por variável e por local."""
    largo = meteo.pivot(index="time", columns="local")
    largo.columns = [f"{variavel}_{local}" for variavel, local in largo.columns]
    return largo.reset_index()
