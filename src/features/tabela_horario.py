import pandas as pd

INSTANTANEAS = ["temperature_2m", "wind_speed_100m"]
HORA_ANTERIOR = ["precipitation", "shortwave_radiation"]


def meteo_largo(meteo: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por hora, com uma coluna por variável e por local."""
    largo = meteo.pivot(index="time", columns="local")
    largo.columns = [f"{variavel}_{local}" for variavel, local in largo.columns]
    return largo.reset_index()


def alinhar_com_o_mercado(meteo: pd.DataFrame) -> pd.DataFrame:
    """A radiação e a precipitação do Open-Meteo referem-se à hora anterior.
    Passa-as para a hora de início, como no mercado."""
    instantaneas = meteo[["time", "local", *INSTANTANEAS]]
    hora_anterior = meteo[["time", "local", *HORA_ANTERIOR]].copy()

    hora_anterior["time"] = hora_anterior["time"] - pd.Timedelta(hours=1)

    return instantaneas.merge(hora_anterior, on=["time", "local"], how="left")
