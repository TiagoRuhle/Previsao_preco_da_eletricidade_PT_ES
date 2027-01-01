import time
from datetime import timedelta

from src.config import PASTA_METEO_PREVISTA
from src.datas import hoje_em_madrid
from src.ingest.meteo import descarregar_ano, ficheiro_completo, periodo_ano
from src.locais import ler_locais

URL_PREVISTA = "https://previous-runs-api.open-meteo.com/v1/forecast"
# A previsão feita 48 horas antes: a única sempre disponível às 11h de D−1 (notebook 11).
SUFIXO = "_previous_day2"
# A API só guarda as previsões desde 2024 (completas desde 17/2/2024, notebook 11).
ANO_INICIO = 2024


if __name__ == "__main__":
    PASTA_METEO_PREVISTA.mkdir(parents=True, exist_ok=True)

    locais = ler_locais()
    # Até ao ano de amanhã: a 31 de dezembro, a previsão para amanhã já é do ano seguinte.
    for ano in range(ANO_INICIO, (hoje_em_madrid() + timedelta(days=1)).year + 1):
        caminho = PASTA_METEO_PREVISTA / f"meteo_prevista_{ano}.parquet"

        if ficheiro_completo(caminho, ano, locais):
            print(f"{ano}: completo, a saltar")
            continue

        # Até amanhã (atraso de −1 dia): a previsão para amanhã já existe.
        periodo = periodo_ano(ano, hoje=hoje_em_madrid(), atraso=-1)
        if periodo is None:
            print(f"{ano}: ainda não há dados, a saltar")
            continue

        print(f"A descarregar {ano}...")
        df = descarregar_ano(*periodo, locais, url=URL_PREVISTA, sufixo=SUFIXO)
        df.to_parquet(caminho, index=False)
        print(f"  {len(df)} linhas guardadas em {caminho}")
        time.sleep(2)
