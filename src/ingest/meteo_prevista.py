import time
from datetime import date

from src.config import PASTA_METEO_PREVISTA
from src.ingest.meteo import descarregar_ano, ficheiro_completo, periodo_ano

URL_PREVISTA = "https://previous-runs-api.open-meteo.com/v1/forecast"
SUFIXO = "_previous_day2"
ANO_INICIO = 2024


if __name__ == "__main__":
    PASTA_METEO_PREVISTA.mkdir(parents=True, exist_ok=True)

    for ano in range(ANO_INICIO, date.today().year + 1):
        caminho = PASTA_METEO_PREVISTA / f"meteo_prevista_{ano}.parquet"

        if ficheiro_completo(caminho, ano):
            print(f"{ano}: completo, a saltar")
            continue

        periodo = periodo_ano(ano, hoje=date.today(), atraso=0)
        if periodo is None:
            print(f"{ano}: ainda não há dados, a saltar")
            continue

        print(f"A descarregar {ano}...")
        df = descarregar_ano(*periodo, url=URL_PREVISTA, sufixo=SUFIXO)
        df.to_parquet(caminho, index=False)
        print(f"  {len(df)} linhas guardadas em {caminho}")
        time.sleep(2)
