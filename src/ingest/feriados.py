from pathlib import Path

import holidays
import pandas as pd

PAISES = ["PT", "ES"]
ANOS = range(2021, 2028)
CAMINHO = Path("data/raw/feriados.parquet")


def feriados_pais(pais: str) -> pd.DataFrame:
    lista_feriados = holidays.country_holidays(pais, years=ANOS)
    df = pd.DataFrame(lista_feriados.items(), columns=["data", "nome"])
    df["pais"] = pais
    return df


if __name__ == "__main__":
    dfs = [feriados_pais(pais) for pais in PAISES]
    df = pd.concat(dfs, ignore_index=True)
    df = df.sort_values(["data", "pais"], ignore_index=True)
    
    ano = pd.to_datetime(df["data"]).dt.year
    print(df.groupby(["pais", ano]).size().unstack())

    CAMINHO.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(CAMINHO, index=False)
    print(f"{len(df)} feriados guardados em {CAMINHO}")