import pandas as pd

from src.models.linear import preparar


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
