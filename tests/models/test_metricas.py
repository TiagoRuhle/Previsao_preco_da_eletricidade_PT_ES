import pandas as pd
import pytest

from src.models.metricas import mae, mae_por_grupo, melhoria, rmse

REAL = pd.Series([10.0, 20.0, 30.0])
PREVISTO = pd.Series([12.0, 18.0, 30.0])


def test_mae():
    assert mae(REAL, PREVISTO) == pytest.approx(4 / 3)


def test_rmse():
    assert rmse(REAL, PREVISTO) == pytest.approx((8 / 3) ** 0.5)


def test_rmse_igual_ao_mae_com_erros_iguais():
    previsto = REAL + 5  # erro de 5 em todas as horas
    assert rmse(REAL, previsto) == pytest.approx(mae(REAL, previsto))


def test_melhoria():
    assert melhoria(8, 10) == pytest.approx(0.2)


def test_valores_em_falta_dao_erro():
    real = pd.Series([1.0, 2.0, None])
    previsto = pd.Series([1.0, 2.0, 3.0])
    with pytest.raises(ValueError):
        mae(real, previsto)
    with pytest.raises(ValueError):
        rmse(real, previsto)
    with pytest.raises(ValueError):
        mae_por_grupo(real, previsto, pd.Series(["A", "A", "B"]))


def test_mae_por_grupo():
    real = pd.Series([10.0, 20.0, 30.0, 40.0])
    previsto = pd.Series([12.0, 18.0, 30.0, 50.0])
    grupos = pd.Series(["A", "A", "B", "B"])
    resultado = mae_por_grupo(real, previsto, grupos)
    assert resultado["A"] == pytest.approx(2)
    assert resultado["B"] == pytest.approx(5)
