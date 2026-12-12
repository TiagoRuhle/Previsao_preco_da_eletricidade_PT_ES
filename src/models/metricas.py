import numpy as np
import pandas as pd


def _verificar(real: pd.Series, previsto: pd.Series) -> None:
    """Para com um erro claro se faltarem valores."""
    if real.isna().any() or previsto.isna().any():
        raise ValueError("Há valores em falta: o erro seria calculado só com parte das horas")


def mae(real: pd.Series, previsto: pd.Series) -> float:
    """Erro absoluto médio, em €/MWh."""
    _verificar(real, previsto)
    return (real - previsto).abs().mean()


def rmse(real: pd.Series, previsto: pd.Series) -> float:
    """Raiz do erro quadrático médio, em €/MWh."""
    _verificar(real, previsto)
    return np.sqrt(((real - previsto) ** 2).mean())


def melhoria(mae_modelo: float, mae_baseline: float) -> float:
    """Fração em que o modelo erra menos do que a baseline (0,2 = 20% menos)."""
    _verificar(pd.Series([mae_modelo]), pd.Series([mae_baseline]))
    return (mae_baseline - mae_modelo) / mae_baseline if mae_baseline != 0 else 0


def mae_por_grupo(real: pd.Series, previsto: pd.Series, grupos: pd.Series) -> pd.Series:
    """O MAE de cada grupo (por exemplo, por hora do dia)."""
    _verificar(real, previsto)
    return (real - previsto).abs().groupby(grupos).mean()
