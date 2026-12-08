import time
from datetime import date

import pandas as pd
import requests


def cortar_periodo(dados, inicio: pd.Timestamp, fim: pd.Timestamp):
    """Fica só com as linhas em [inicio, fim): inclui o início, exclui o fim."""
    dados = dados[(dados.index >= inicio) & (dados.index < fim)]
    return dados


def para_horario_utc(dados):
    """Converte o índice para UTC e agrega por hora (média dos períodos de 15 minutos)."""
    dados = dados.tz_convert("UTC")
    dados = dados.resample("h").mean()
    return dados


def periodo_mes(ano: int, mes: int, hoje: date) -> tuple[pd.Timestamp, pd.Timestamp] | None:
    """Intervalo [inicio, fim) a pedir para o mês, em hora de Madrid,
    ou None se ainda não houver nenhum dia completo desse mês."""

    inicio = pd.Timestamp(year=ano, month=mes, day=1, tz="Europe/Madrid")
    if mes == 12:
        proximo_mes = pd.Timestamp(year=ano + 1, month=1, day=1, tz="Europe/Madrid")
    else:
        proximo_mes = pd.Timestamp(year=ano, month=mes + 1, day=1, tz="Europe/Madrid")

    hoje_madrid = pd.Timestamp(hoje, tz="Europe/Madrid")
    fim = min(proximo_mes, hoje_madrid)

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
