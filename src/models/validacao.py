from collections.abc import Callable

import pandas as pd

from src.models.divisao import INICIO_TESTE, INICIO_VALIDACAO, dobras_mensais


def validar(
    tempos: pd.Series,
    X: pd.DataFrame,
    y: pd.Series,
    criar_modelo: Callable,
    X_previsao: pd.DataFrame | None = None,
    inicio: pd.Timestamp = INICIO_VALIDACAO,
    fim: pd.Timestamp = INICIO_TESTE,
) -> pd.DataFrame:
    """Para cada mês entre `inicio` e `fim` (por omissão, os meses de validação), treina um modelo
    com todas as horas anteriores e prevê esse mês.
    Devolve uma tabela com a hora, o preço real, o previsto e a baseline igual a ontem.
    O `X_previsao`, se for dado, é usado para prever (por exemplo, com a meteorologia prevista),
    enquanto o `X` é usado para treinar. Por omissão, os dois são o mesmo."""
    partes = []
    if X_previsao is None:
        X_previsao = X
    for treino, validacao in dobras_mensais(tempos, inicio, fim):
        modelo = criar_modelo()
        modelo.fit(X[treino], y[treino])
        previsto = modelo.predict(X_previsao[validacao])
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
