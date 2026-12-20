import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LinearRegression

from src.models.divisao import FUSO
from src.models.validacao import validar


def dados_lineares() -> tuple[pd.Series, pd.DataFrame, pd.Series]:
    """Um dia por linha, de dezembro de 2024 a novembro de 2025, em que o preço é exatamente
    2 × preco_24h + 1. Cobre um mês de treino antes da validação, e os 11 meses de validação."""
    dias = pd.date_range("2024-12-01", "2025-11-30", freq="D", tz=FUSO).tz_convert("UTC")
    tempos = pd.Series(dias)
    x = np.arange(len(dias), dtype=float) % 50
    X = pd.DataFrame({"preco_24h": x})
    y = pd.Series(2 * x + 1)
    return tempos, X, y


def test_validar_aprende_uma_relacao_linear():
    tempos, X, y = dados_lineares()
    resultado = validar(tempos, X, y, criar_modelo=LinearRegression)
    assert len(resultado) == 334
    assert resultado["previsto"].tolist() == pytest.approx(resultado["real"].tolist())


def test_validar_sem_leakage():
    tempos, X, y = dados_lineares()
    alterado = y.copy()
    novembro = tempos >= pd.Timestamp("2025-11-01", tz=FUSO)
    alterado[novembro] = 9999

    antes = validar(tempos, X, y, criar_modelo=LinearRegression)
    depois = validar(tempos, X, alterado, criar_modelo=LinearRegression)

    assert antes["previsto"].tolist() == pytest.approx(depois["previsto"].tolist())


def test_validar_preve_com_o_x_previsao():
    tempos, X, y = dados_lineares()
    X_previsao = X + 1
    resultado = validar(tempos, X, y, criar_modelo=LinearRegression, X_previsao=X_previsao)
    # O modelo treinou com o X (preço = 2 × x + 1) e previu com x + 1: a previsão sobe 2.
    diferenca = resultado["previsto"] - resultado["real"]
    assert diferenca.tolist() == pytest.approx([2.0] * len(resultado))


def test_validar_com_outro_periodo():
    tempos, X, y = dados_lineares()
    resultado = validar(
        tempos,
        X,
        y,
        criar_modelo=LinearRegression,
        inicio=pd.Timestamp("2025-10-01", tz=FUSO),
        fim=pd.Timestamp("2025-12-01", tz=FUSO),
    )
    assert len(resultado) == 61
