from collections.abc import Callable

import pandas as pd

from src.models.arvores import criar_lightgbm
from src.models.metricas import mae
from src.models.validacao import validar


def avaliar(
    tempos: pd.Series,
    X: pd.DataFrame,
    y: pd.Series,
    criar_modelo: Callable = criar_lightgbm,
    X_previsao: pd.DataFrame | None = None,
) -> float:
    """O MAE de um modelo na validação mensal, nas horas em que a baseline tem valor,
    para as experiências serem sempre comparadas nas mesmas horas."""
    resultado = validar(tempos, X, y, criar_modelo, X_previsao=X_previsao)
    comuns = resultado.dropna(subset=["ontem"])
    return mae(comuns["real"], comuns["previsto"])
