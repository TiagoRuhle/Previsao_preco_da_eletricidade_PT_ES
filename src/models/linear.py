from pathlib import Path

import pandas as pd
from sklearn.linear_model import LinearRegression

from src.models.divisao import INICIO_TESTE, INICIO_VALIDACAO, dobras_mensais
from src.models.metricas import mae, melhoria, rmse

ENTRADA = Path("data/processed/features.parquet")
ALVO = "preco"
CATEGORICAS = ["hora_es", "dia_semana_es", "mes"]


def preparar(features: pd.DataFrame) -> tuple[pd.Series, pd.DataFrame, pd.Series]:
    """Prepara a tabela de features para a regressão linear: tira as linhas com valores em
    falta, e transforma as categorias numa coluna de 0 e 1 por valor.
    Devolve as horas, o X (as features) e o y (o alvo)."""
    completas = features.dropna()
    tempos = completas["time"]
    y = completas[ALVO]
    X = completas.drop(columns=["time", ALVO])
    X = pd.get_dummies(X, columns=CATEGORICAS, drop_first=True, dtype=float)
    return tempos, X, y


def validar(tempos: pd.Series, X: pd.DataFrame, y: pd.Series) -> pd.DataFrame:
    """Para cada mês de validação, treina com todas as horas anteriores e prevê esse mês.
    Devolve uma tabela com a hora, o preço real, o previsto e a baseline igual a ontem."""
    partes = []
    for treino, validacao in dobras_mensais(tempos, INICIO_VALIDACAO, INICIO_TESTE):
        modelo = LinearRegression()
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


if __name__ == "__main__":
    features = pd.read_parquet(ENTRADA)
    tempos, X, y = preparar(features)
    resultado = validar(tempos, X, y)

    mae_modelo = mae(resultado["real"], resultado["previsto"])
    mae_ontem = mae(resultado["real"], resultado["ontem"])
    rmse_modelo = rmse(resultado["real"], resultado["previsto"])
    rmse_ontem = rmse(resultado["real"], resultado["ontem"])
    ganho = melhoria(mae_modelo, mae_ontem)

    print(f"Horas avaliadas: {len(resultado)}")
    print(f"Regressão linear: MAE {mae_modelo:.2f}, RMSE {rmse_modelo:.2f}")
    print(f"Igual a ontem:    MAE {mae_ontem:.2f}, RMSE {rmse_ontem:.2f}")
    print(f"Melhoria: {melhoria(mae_modelo, mae_ontem):.1%}")
