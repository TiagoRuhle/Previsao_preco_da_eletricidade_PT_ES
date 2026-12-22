import os
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv
from entsoe import EntsoePandasClient
from entsoe.exceptions import NoMatchingDataError

from src.config import FUSO, PASTA_MERCADO

PAISES = ["PT", "ES"]
ANO_INICIO = 2021
# A execução diária descarrega até ao fim de amanhã: os preços de hoje (já publicados)
# e o consumo previsto de amanhã. Os preços de amanhã só saem às 13h de Madrid.
DIAS_A_FRENTE = 2


def cortar_periodo(dados, inicio: pd.Timestamp, fim: pd.Timestamp):
    """Fica só com as linhas em [inicio, fim): inclui o início, exclui o fim."""
    dados = dados[(dados.index >= inicio) & (dados.index < fim)]
    return dados


def para_horario_utc(dados):
    """Converte o índice para UTC e agrega por hora (média dos períodos de 15 minutos)."""
    dados = dados.tz_convert("UTC")
    dados = dados.resample("h").mean()
    return dados


def periodo_mes(
    ano: int, mes: int, hoje: date, dias_a_frente: int = 0
) -> tuple[pd.Timestamp, pd.Timestamp] | None:
    """Intervalo [inicio, fim) a pedir para o mês, em hora de Madrid,
    ou None se ainda não houver nenhum dia completo desse mês."""

    inicio = pd.Timestamp(year=ano, month=mes, day=1, tz=FUSO)
    if mes == 12:
        proximo_mes = pd.Timestamp(year=ano + 1, month=1, day=1, tz=FUSO)
    else:
        proximo_mes = pd.Timestamp(year=ano, month=mes + 1, day=1, tz=FUSO)

    hoje_madrid = pd.Timestamp(hoje, tz=FUSO)
    fim = min(proximo_mes, hoje_madrid + pd.DateOffset(days=dias_a_frente))

    if fim <= inicio:
        return None

    return inicio, fim


def com_tentativas(funcao, tentativas: int = 4, espera: float = 10, dormir=time.sleep):
    """Chama `funcao()`. Se falhar com um erro do servidor (5xx) ou de ligação,
    espera e tenta outra vez, com esperas a dobrar. Erros 4xx não se repetem."""
    for i in range(tentativas):
        try:
            return funcao()
        except requests.exceptions.HTTPError as erro:
            if erro.response.status_code < 500:
                raise
            ultimo_erro = erro
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as erro:
            ultimo_erro = erro
        if i < tentativas - 1:
            dormir(espera * 2**i)
        else:
            raise ultimo_erro


def descarregar_mes(cliente, pais: str, inicio: pd.Timestamp, fim: pd.Timestamp) -> pd.DataFrame:
    """Preços e previsão de consumo de um país em [inicio, fim), por hora em UTC.
    Colunas: time, preco, consumo_previsto, pais. Nas horas ainda sem preço (por exemplo,
    amanhã de manhã), o preço fica em falta."""
    previsao = com_tentativas(lambda: cliente.query_load_forecast(pais, start=inicio, end=fim))[
        "Forecasted Load"
    ]
    previsao = para_horario_utc(cortar_periodo(previsao, inicio, fim))

    try:
        precos = com_tentativas(lambda: cliente.query_day_ahead_prices(pais, start=inicio, end=fim))
        precos = para_horario_utc(cortar_periodo(precos, inicio, fim))
    except NoMatchingDataError:
        # Ainda não há nenhum preço neste período (por exemplo, só amanhã): ficam em falta.
        precos = pd.Series(index=previsao.index, dtype=float)

    df = pd.DataFrame({"preco": precos, "consumo_previsto": previsao})
    df = df.rename_axis("time").reset_index()
    df["pais"] = pais
    return df


def ficheiro_completo(
    caminho: Path, fim: pd.Timestamp, sem_preco_desde: pd.Timestamp | None = None
) -> bool:
    """True se o ficheiro existe, já tem a última hora antes de `fim`, e não tem preços em
    falta antes de `sem_preco_desde` (por omissão, em nenhuma hora). Assim, um ficheiro
    descarregado de manhã, com os preços de amanhã em falta, volta a ser descarregado
    quando esses preços já deviam existir."""
    if not caminho.exists():
        return False

    df = pd.read_parquet(caminho, columns=["time", "preco"])
    ultima_hora = fim.tz_convert("UTC") - pd.Timedelta(hours=1)
    if df["time"].max() < ultima_hora:
        return False

    precos = df["preco"]
    if sem_preco_desde is not None:
        precos = precos[df["time"] < sem_preco_desde]
    return not precos.isna().any()


if __name__ == "__main__":
    load_dotenv()
    cliente = EntsoePandasClient(api_key=os.environ["ENTSOE_API_KEY"], timeout=120)
    PASTA_MERCADO.mkdir(parents=True, exist_ok=True)
    agora = pd.Timestamp.now(tz=FUSO)
    hoje = agora.date()
    amanha = agora.normalize() + pd.DateOffset(days=1)

    for pais in PAISES:
        for ano in range(ANO_INICIO, (hoje + timedelta(days=1)).year + 1):
            for mes in range(1, 13):
                periodo = periodo_mes(ano, mes, hoje, dias_a_frente=DIAS_A_FRENTE)
                if periodo is None:
                    continue
                inicio, fim = periodo

                caminho = PASTA_MERCADO / f"{pais}_{ano}-{mes:02d}.parquet"
                if ficheiro_completo(caminho, fim, sem_preco_desde=amanha):
                    print(f"{pais} {ano}-{mes:02d}: completo, a saltar")
                    continue

                print(f"{pais} {ano}-{mes:02d}: a descarregar...")
                try:
                    df = descarregar_mes(cliente, pais, inicio, fim)
                except NoMatchingDataError:
                    print("  sem dados na ENTSO-E, a saltar")
                    continue
                except requests.exceptions.HTTPError as erro:
                    codigo = erro.response.status_code
                    if codigo < 500:
                        raise SystemExit(f"Erro {codigo} no pedido: o token está certo?") from None
                    print(f"  erro {codigo} do servidor; fica para a próxima execução")
                    continue

                df.to_parquet(caminho, index=False)
                print(f"  {len(df)} horas guardadas")
                time.sleep(1)
