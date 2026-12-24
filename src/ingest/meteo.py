import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests

from src.ingest.pedidos import com_tentativas
from src.config import PASTA_METEO
from src.datas import hoje_em_madrid

URL = "https://archive-api.open-meteo.com/v1/archive"
VARIAVEIS = "temperature_2m,wind_speed_100m,precipitation,shortwave_radiation"

LOCAIS = {
    "lisboa": (38.72, -9.14),
    "porto": (41.15, -8.61),
    "beja": (38.02, -7.86),
    "viseu": (40.66, -7.91),
    "madrid": (40.42, -3.70),
    "sevilha": (37.39, -5.98),
    "saragoca": (41.65, -0.88),
}


def periodo_ano(ano: int, hoje: date, atraso: int = 7) -> tuple[date, date] | None:
    """Devolve o período a descarregar para `ano`, ou None se ainda não houver dados.
    O atraso é o nr de dias que a fonte demora a publicar os dados (7 no arquivo do Open-Meteo)."""
    inicio = date(ano, 1, 1)
    fim = min(date(ano, 12, 31), hoje - timedelta(days=atraso))
    if fim < inicio:
        return None
    return inicio, fim


def pedir(url: str, params: dict) -> requests.Response:
    """Um pedido GET que dá erro se a resposta não for sucesso (para o com_tentativas repetir)."""
    resposta = requests.get(url, params=params, timeout=120)
    resposta.raise_for_status()
    return resposta


def descarregar_ano(inicio: date, fim: date, url: str = URL, sufixo: str = "") -> pd.DataFrame:
    params = {
        "latitude": ",".join(str(lat) for lat, lon in LOCAIS.values()),
        "longitude": ",".join(str(lon) for lat, lon in LOCAIS.values()),
        "start_date": inicio.isoformat(),
        "end_date": fim.isoformat(),
        "hourly": ",".join(f"{v}{sufixo}" for v in VARIAVEIS.split(",")),
        "timezone": "UTC",
    }
    resposta = com_tentativas(lambda: pedir(url, params))
    resposta.raise_for_status()
    return resposta_para_df(resposta.json(), sufixo)


def ficheiro_completo(caminho: Path, ano: int) -> bool:
    if not caminho.exists():
        return False

    df = pd.read_parquet(caminho, columns=["time"])
    return df["time"].max() >= pd.Timestamp(f"{ano}-12-31 23:00", tz="UTC")


def resposta_para_df(resposta_json: list, sufixo: str = "") -> pd.DataFrame:
    """Converte a resposta do Open-Meteo numa tabela longa: uma linha por hora e por local."""
    tabelas = []
    for nome, ponto in zip(LOCAIS.keys(), resposta_json, strict=True):
        df_ponto = pd.DataFrame(ponto["hourly"])
        df_ponto["local"] = nome
        tabelas.append(df_ponto)

    df = pd.concat(tabelas, ignore_index=True)
    df["time"] = pd.to_datetime(df["time"], utc=True)
    df.columns = df.columns.str.removesuffix(sufixo)
    return df


if __name__ == "__main__":
    PASTA_METEO.mkdir(parents=True, exist_ok=True)

    for ano in range(2021, hoje_em_madrid().year + 1):
        caminho = PASTA_METEO / f"meteo_{ano}.parquet"

        if ficheiro_completo(caminho, ano):
            print(f"{ano}: completo, a saltar")
            continue

        periodo = periodo_ano(ano, hoje=hoje_em_madrid())
        if periodo is None:
            print(f"{ano}: ainda não há dados, a saltar")
            continue

        print(f"A descarregar {ano}...")
        df = descarregar_ano(*periodo)
        df.to_parquet(caminho, index=False)
        print(f"  {len(df)} linhas guardadas em {caminho}")
        time.sleep(2)
