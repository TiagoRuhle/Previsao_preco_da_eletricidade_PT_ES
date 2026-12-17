from collections.abc import Callable

import pandas as pd

from src.models.divisao import INICIO_TESTE, INICIO_VALIDACAO, dobras_mensais


def validar(
    tempos: pd.Series, X: pd.DataFrame, y: pd.Series, criar_modelo: Callable
) -> pd.DataFrame:
    """Para cada mês de validação, treina com todas as horas anteriores e prevê esse mês.
    Devolve uma tabela com a hora, o preço real, o previsto e a baseline igual a ontem."""
    partes = []
    for treino, validacao in dobras_mensais(tempos, INICIO_VALIDACAO, INICIO_TESTE):
        modelo = criar_modelo()
        modelo.fit(X[treino], y[treino])
        previsto = modelo.predict(X[validacao])
        partes.append(
            pd.DataFrame(
                {
                    "time": tempos[validacao],
                    "real": y[validacao],
                    "previsto": previsto,
                    "ontem": X.loc[validacao, "preco_24h"],
                }
            )
        )
    return pd.concat(partes, ignore_index=True)
