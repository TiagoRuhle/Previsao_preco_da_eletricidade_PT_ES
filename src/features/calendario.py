from pathlib import Path

import pandas as pd

FERIADOS = Path("data/raw/feriados.parquet")
SAIDA = Path("data/processed/calendario.parquet")
DATA_INICIO = "2021-01-01 00:00"
DATA_FIM = "2027-12-31 23:00"


def construir_calendario(inicio: str, fim: str, feriados: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por hora entre `inicio` e `fim` (hora de Madrid, a do mercado),
    com o tempo guardado em UTC e as colunas de calendário."""
    horas = pd.date_range(
        pd.Timestamp(inicio, tz="Europe/Madrid"),
        pd.Timestamp(fim, tz="Europe/Madrid"),
        freq="h",
    )
    df = pd.DataFrame({"time": horas.tz_convert("UTC")})
    
    df["hora_local_pt"] = df["time"].dt.tz_convert("Europe/Lisbon")
    df["hora_local_es"] = df["time"].dt.tz_convert("Europe/Madrid")

    df["hora_es"] = df["hora_local_es"].dt.hour
    df["dia_semana_es"] = df["hora_local_es"].dt.day_of_week
    df["mes"] = df["hora_local_es"].dt.month
    
    feriados_pt = set(feriados.loc[feriados["pais"] == "PT", "data"])
    df["feriado_pt"] = df["hora_local_pt"].dt.date.isin(feriados_pt)

    feriados_es = set(feriados.loc[feriados["pais"] == "ES", "data"])
    df["feriado_es"] = df["hora_local_es"].dt.date.isin(feriados_es)

    return df


if __name__ == "__main__":
    feriados = pd.read_parquet(FERIADOS)
    cal = construir_calendario(DATA_INICIO, DATA_FIM, feriados)
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    cal.to_parquet(SAIDA, index=False)
    print(cal.head())
    print(len(cal), "horas")
    print(cal[["feriado_pt", "feriado_es"]].sum())