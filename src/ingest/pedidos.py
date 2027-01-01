import time

import requests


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


def pedir(url: str, params: dict) -> requests.Response:
    """Um pedido GET que dá erro se a resposta não for sucesso (para o com_tentativas repetir)."""
    resposta = requests.get(url, params=params, timeout=120)
    resposta.raise_for_status()
    return resposta
