import pandas as pd
import pytest

from src.config import FUSO
from src.models.arvores import PARAMETROS, criar_escolhido, criar_lightgbm, preparar, preparar_v2


def features_falsas() -> pd.DataFrame:
    """Três horas com as colunas que o preparar trata de forma especial, e uma feature normal."""
    return pd.DataFrame(
        {
            "time": pd.date_range("2025-03-01", periods=3, freq="h", tz="UTC"),
            "hora_es": [0, 1, 2],
            "dia_semana_es": [5, 5, 5],
            "mes": [3, 3, 3],
            "feriado_pt": [False, False, False],
            "consumo_pt": [5000.0, 5000.0, 5000.0],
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


def test_preparar_tira_as_features_sem_uso():
    tempos, X, y = preparar(features_falsas())
    assert "mes" not in X.columns
    tempos, X, y = preparar(features_falsas(), sem_uso=[])
    assert "mes" in X.columns


def test_preparar_fica_so_com_as_horas_desde_o_inicio_do_treino():
    features = features_falsas()
    features.loc[0, "time"] = pd.Timestamp("2022-06-01", tz="UTC")

    # Por omissão, o treino começa em 2023: a linha 0 (de 2022) sai.
    tempos, X, y = preparar(features)
    assert 0 not in X.index
    assert y.tolist() == [200.0]

    # Com um início mais cedo, a linha 0 fica.
    tempos, X, y = preparar(features, inicio_treino=pd.Timestamp("2022-01-01", tz=FUSO))
    assert 0 in X.index


def test_criar_lightgbm_aceita_hiperparametros():
    modelo = criar_lightgbm(n_estimators=50)
    assert modelo.n_estimators == 50
    # A semente fixa mantém-se.
    assert modelo.random_state == 0


def test_criar_lightgbm_deixa_mudar_a_semente():
    # Antes da mudança, isto dava TypeError (o random_state chegava duas vezes).
    modelo = criar_lightgbm(random_state=5)
    assert modelo.random_state == 5


def test_criar_escolhido_usa_os_hiperparametros_da_afinacao():
    modelo = criar_escolhido()
    assert modelo.learning_rate == PARAMETROS["learning_rate"]
    assert modelo.n_estimators == PARAMETROS["n_estimators"]
    assert modelo.random_state == 0


def test_preparar_v2_treina_com_a_real_e_preve_com_a_prevista():
    real = features_falsas()
    real["vento"] = 1.0
    prevista = features_falsas()
    prevista["vento"] = 2.0

    tempos, X, y, X_previsao = preparar_v2(real, prevista)

    # O X de treino vem da real, e o de previsão da prevista, com as mesmas linhas.
    assert (X["vento"] == 1.0).all()
    assert (X_previsao["vento"] == 2.0).all()
    assert X.index.equals(X_previsao.index)


def test_preparar_v2_recusa_tabelas_com_horas_diferentes():
    real = features_falsas()
    prevista = features_falsas().drop(index=0)
    with pytest.raises(ValueError):
        preparar_v2(real, prevista)
