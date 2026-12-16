import numpy as np
import pandas as pd
import pytest

from src.models.divisao import FUSO
from src.models.linear import preparar, validar


def features_falsas() -> pd.DataFrame:
    """Três horas com as colunas que o preparar trata de forma especial, e uma feature normal."""
    return pd.DataFrame(
        {
            "time": pd.date_range("2025-03-01", periods=3, freq="h", tz="UTC"),
            "hora_es": [0, 1, 2],
            "dia_semana_es": [5, 5, 5],
            "mes": [3, 3, 3],
            "preco_24h": [10.0, 20.0, 30.0],
            "preco": [100.0, 200.0, 300.0],
        }
    )


def dados_lineares() -> tuple[pd.Series, pd.DataFrame, pd.Series]:
    """Um dia por linha, de dezembro de 2024 a novembro de 2025, em que o preço é exatamente
    2 × preco_24h + 1. Cobre um mês de treino antes da validação, e os 11 meses de validação."""
    dias = pd.date_range("2024-12-01", "2025-11-30", freq="D", tz=FUSO).tz_convert("UTC")
    tempos = pd.Series(dias)
    x = np.arange(len(dias), dtype=float) % 50
    X = pd.DataFrame({"preco_24h": x})
    y = pd.Series(2 * x + 1)
    return tempos, X, y


def test_preparar_separa_o_alvo():
    tempos, X, y = preparar(features_falsas())
    assert y.tolist() == [100.0, 200.0, 300.0]
    assert "time" not in X.columns
    assert "preco" not in X.columns


def test_preparar_tira_as_linhas_com_valores_em_falta():
    features = features_falsas()
    features.loc[1, "preco_24h"] = float("nan")
    tempos, X, y = preparar(features)
    assert len(tempos) == 2
    assert len(X) == 2
    assert len(y) == 2
    assert y.tolist() == [100.0, 300.0]


def test_preparar_uma_coluna_por_hora():
    tempos, X, y = preparar(features_falsas())
    assert "hora_es_1" in X.columns
    assert "hora_es_2" in X.columns
    assert "hora_es_0" not in X.columns
    assert "hora_es" not in X.columns
    assert X.loc[2, "hora_es_2"] == 1
    assert X.loc[2, "hora_es_1"] == 0


def test_validar_aprende_uma_relacao_linear():
    tempos, X, y = dados_lineares()
    resultado = validar(tempos, X, y)
    assert len(resultado) == 334
    assert resultado["previsto"].tolist() == pytest.approx(resultado["real"].tolist())


def test_validar_sem_leakage():
    tempos, X, y = dados_lineares()
    alterado = y.copy()
    novembro = tempos >= pd.Timestamp("2025-11-01", tz=FUSO)
    alterado[novembro] = 9999

    antes = validar(tempos, X, y)
    depois = validar(tempos, X, alterado)

    assert antes["previsto"].tolist() == pytest.approx(depois["previsto"].tolist())
