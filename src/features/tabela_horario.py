from pathlib import Path

import pandas as pd

INSTANTANEAS = ["temperature_2m", "wind_speed_100m"]
HORA_ANTERIOR = ["precipitation", "shortwave_radiation"]
PASTA_MERCADO = Path("data/raw/entsoe")
PASTA_METEO = Path("data/raw/meteo")
CALENDARIO = Path("data/processed/calendario.parquet")
SAIDA = Path("data/processed/tabela_horaria.parquet")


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


def preencher_hora_isolada(serie: pd.Series) -> pd.Series:
    """Preenche os valores em falta que têm valor na hora anterior e na seguinte."""
    media_vizinhas = (serie.shift(1) + serie.shift(-1)) / 2
    return serie.fillna(media_vizinhas)


def juntar(mercado: pd.DataFrame, meteo: pd.DataFrame, calendario: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por hora e por país, com o mercado, a meteorologia e o calendário."""
    meteo = meteo_largo(alinhar_com_o_mercado(meteo))
    tabela = mercado.merge(meteo, on="time", how="left", validate="many_to_one")
    tabela = tabela.merge(calendario, on="time", how="left", validate="many_to_one")
    return tabela.sort_values(["pais", "time"]).reset_index(drop=True)


def ler_pasta(pasta: Path) -> pd.DataFrame:
    """Lê e junta todos os ficheiros Parquet de uma pasta."""
    return pd.concat(
        [pd.read_parquet(f) for f in sorted(pasta.glob("*.parquet"))], ignore_index=True
    )


if __name__ == "__main__":
    mercado = ler_pasta(PASTA_MERCADO)
    meteo = ler_pasta(PASTA_METEO)
    calendario = pd.read_parquet(CALENDARIO)

    mercado = mercado.sort_values(["pais", "time"])
    mercado["consumo_previsto"] = mercado.groupby("pais")["consumo_previsto"].transform(
        preencher_hora_isolada
    )

    tabela = juntar(mercado, meteo, calendario)
    tabela.to_parquet(SAIDA, index=False)

    print(f"{len(tabela)} linhas, {len(tabela.columns)} colunas")
    print(tabela.isna().sum()[lambda s: s > 0])
