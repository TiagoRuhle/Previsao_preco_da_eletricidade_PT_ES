import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests

URL = "https://archive-api.open-meteo.com/v1/archive"
PASTA = Path("data/raw/meteo")
VARIAVEIS = "temperature_2m,wind_speed_100m,precipitation,shortwave_radiation"

LOCAIS = {
    "lisboa":   (38.72, -9.14),
    "porto":    (41.15, -8.61),
    "beja":     (38.02, -7.86),
    "viseu":    (40.66, -7.91),
    "madrid":   (40.42, -3.70),
    "sevilha":  (37.39, -5.98),
    "saragoca": (41.65, -0.88),
}

def periodo_ano(ano: int, hoje: date) -> tuple[date, date] | None:
    """Devolve o período a descarregar para `ano`, ou None se ainda não houver dados."""
    inicio = date(ano, 1, 1)
    fim = min(date(ano, 12, 31), hoje - timedelta(days=7))
    if fim < inicio:
        return None
    return inicio, fim


def descarregar_ano(inicio: date, fim: date) -> pd.DataFrame:
    params = {
        "latitude": ",".join(str(lat) for lat, lon in LOCAIS.values()),
        "longitude": ",".join(str(lon) for lat, lon in LOCAIS.values()),
        "start_date": inicio.isoformat(),
        "end_date": fim.isoformat(),
        "hourly": VARIAVEIS,
        "timezone": "UTC",
    }
    resposta = requests.get(URL, params=params, timeout=60)
    resposta.raise_for_status()
    return resposta_para_df(resposta.json())


def ficheiro_completo(caminho: Path, ano: int) -> bool:
    if not caminho.exists():
        return False
    
    df = pd.read_parquet(caminho, columns=["time"])
    return df["time"].max() >= pd.Timestamp(f"{ano}-12-31 23:00", tz="UTC")
        
        
def resposta_para_df(resposta_json: list) -> pd.DataFrame:
    """Converte a resposta do Open-Meteo numa tabela longa: uma linha por hora e por local."""
    tabelas = []
    for nome, ponto in zip(LOCAIS.keys(), resposta_json):
        df_ponto = pd.DataFrame(ponto["hourly"])
        df_ponto["local"] = nome
        tabelas.append(df_ponto)
      
    df = pd.concat(tabelas, ignore_index=True)
    df["time"] = pd.to_datetime(df["time"], utc=True)
    return df      
            

if __name__ == "__main__":
    PASTA.mkdir(parents=True, exist_ok=True)

    for ano in range(2021, date.today().year + 1):
        caminho = PASTA / f"meteo_{ano}.parquet"

        if ficheiro_completo(caminho, ano):
            print(f"{ano}: completo, a saltar")
            continue
        
        periodo = periodo_ano(ano, hoje=date.today())
        if periodo is None:
            print(f"{ano}: ainda não há dados, a saltar")
            continue

        print(f"A descarregar {ano}...")
        df = descarregar_ano(*periodo)
        df.to_parquet(caminho, index=False)
        print(f"  {len(df)} linhas guardadas em {caminho}")
        time.sleep(2)