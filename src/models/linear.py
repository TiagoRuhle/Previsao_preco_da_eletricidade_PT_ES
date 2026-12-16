import pandas as pd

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
