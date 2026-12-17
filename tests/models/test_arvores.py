import pandas as pd

from src.models.arvores import criar_lightgbm, preparar


def features_falsas() -> pd.DataFrame:
    """Três horas com as colunas que o preparar trata de forma especial, e uma feature normal."""
    return pd.DataFrame(
        {
            "time": pd.date_range("2025-03-01", periods=3, freq="h", tz="UTC"),
            "hora_es": [0, 1, 2],
            "dia_semana_es": [5, 5, 5],
            "mes": [3, 3, 3],
            "preco_24h": [10.0, float("nan"), 30.0],
            "preco": [100.0, 200.0, float("nan")],
        }
    )


def test_preparar_mantem_os_valores_em_falta_nas_features():
    tempos, X, y = preparar(features_falsas())
    # A linha 1 tem o preco_24h em falta, mas fica: as árvores aceitam valores em falta.
    assert 1 in X.index
    assert pd.isna(X.loc[1, "preco_24h"])


def test_preparar_tira_as_linhas_sem_alvo():
    tempos, X, y = preparar(features_falsas())
    # A linha 2 não tem preço, por isso sai das três saídas.
    assert y.tolist() == [100.0, 200.0]
    assert len(X) == 2
    assert len(tempos) == 2


def test_preparar_mantem_as_categorias_como_numeros():
    tempos, X, y = preparar(features_falsas())
    # A hora continua numa só coluna, com os números, sem colunas de 0 e 1.
    assert X["hora_es"].tolist() == [0, 1]
    assert "hora_es_1" not in X.columns
    # E o time e o alvo não são features.
    assert "time" not in X.columns
    assert "preco" not in X.columns


def test_criar_lightgbm_e_reprodutivel():
    # Dados pequenos, com alguma variação, para o modelo ter o que aprender.
    X = pd.DataFrame({"x": range(200)})
    y = pd.Series([v % 7 for v in range(200)], dtype=float)

    primeiro = criar_lightgbm().fit(X, y).predict(X)
    segundo = criar_lightgbm().fit(X, y).predict(X)

    assert primeiro.tolist() == segundo.tolist()
