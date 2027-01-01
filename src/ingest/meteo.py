import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from src.config import PASTA_METEO
from src.datas import hoje_em_madrid
from src.ingest.pedidos import com_tentativas, pedir
from src.locais import ler_locais

URL = "https://archive-api.open-meteo.com/v1/archive"
VARIAVEIS = "temperature_2m,wind_speed_100m,precipitation,shortwave_radiation"


def periodo_ano(ano: int, hoje: date, atraso: int = 7) -> tuple[date, date] | None:
    """Devolve o período a descarregar para `ano`, ou None se ainda não houver dados.
    O atraso é o nr de dias que a fonte demora a publicar os dados (7 no arquivo do Open-Meteo)."""
    inicio = date(ano, 1, 1)
    fim = min(date(ano, 12, 31), hoje - timedelta(days=atraso))
    if fim < inicio:
        return None
    return inicio, fim


def descarregar_ano(
    inicio: date,
    fim: date,
    locais: dict[str, tuple[float, float]],
    url: str = URL,
    sufixo: str = "",
) -> pd.DataFrame:
    params = {
        "latitude": ",".join(str(lat) for lat, lon in locais.values()),
        "longitude": ",".join(str(lon) for lat, lon in locais.values()),
        "start_date": inicio.isoformat(),
        "end_date": fim.isoformat(),
        "hourly": ",".join(f"{v}{sufixo}" for v in VARIAVEIS.split(",")),
        "timezone": "UTC",
    }
    resposta = com_tentativas(lambda: pedir(url, params))
    return resposta_para_df(resposta.json(), locais, sufixo)


def ficheiro_completo(caminho: Path, ano: int, locais: dict[str, tuple[float, float]]) -> bool:
    """True se o ficheiro existe, chega à última hora do ano, e tem todos os locais. Um local
    acrescentado ao config/locais.csv faz o ano ser descarregado outra vez, com todos os locais."""
    if not caminho.exists():
        return False
    df = pd.read_parquet(caminho, columns=["time", "local"])
    chega_ao_fim = df["time"].max() >= pd.Timestamp(f"{ano}-12-31 23:00", tz="UTC")
    tem_os_locais = set(df["local"].unique()) >= set(locais.keys())
    return chega_ao_fim and tem_os_locais


def resposta_para_df(
    resposta_json: list, locais: dict[str, tuple[float, float]], sufixo: str = ""
) -> pd.DataFrame:
    """Converte a resposta do Open-Meteo numa tabela longa: uma linha por hora e por local."""
    tabelas = []
    for nome, ponto in zip(locais.keys(), resposta_json, strict=True):
        df_ponto = pd.DataFrame(ponto["hourly"])
        df_ponto["local"] = nome
        tabelas.append(df_ponto)

    df = pd.concat(tabelas, ignore_index=True)
    df["time"] = pd.to_datetime(df["time"], utc=True)
    df.columns = df.columns.str.removesuffix(sufixo)
    return df


if __name__ == "__main__":
    PASTA_METEO.mkdir(parents=True, exist_ok=True)

    locais = ler_locais()
    for ano in range(2021, hoje_em_madrid().year + 1):
        caminho = PASTA_METEO / f"meteo_{ano}.parquet"

        if ficheiro_completo(caminho, ano, locais):
            print(f"{ano}: completo, a saltar")
            continue

        periodo = periodo_ano(ano, hoje=hoje_em_madrid())
        if periodo is None:
            print(f"{ano}: ainda não há dados, a saltar")
            continue

        print(f"A descarregar {ano}...")
        df = descarregar_ano(*periodo, locais)
        df.to_parquet(caminho, index=False)
        print(f"  {len(df)} linhas guardadas em {caminho}")
        time.sleep(2)
