import pandas as pd

HORAS_DIA = 24
HORAS_SEMANA = 7 * HORAS_DIA


def deslocar(precos: pd.Series, horas: int) -> pd.Series:
    """O preço de há `horas` horas, alinhado com cada hora da série.
    `precos` tem de ter as horas (UTC) como índice."""
    return precos.shift(freq=f"{horas}h").reindex(precos.index)


def igual_a_ontem(precos: pd.Series) -> pd.Series:
    """O preço de cada hora é igual ao da mesma hora do dia anterior."""
    return deslocar(precos, HORAS_DIA)


def igual_semana_passada(precos: pd.Series) -> pd.Series:
    """O preço de cada hora é igual ao da mesma hora, no mesmo dia da semana anterior."""
    return deslocar(precos, HORAS_SEMANA)


def media_semanas(precos: pd.Series, semanas: int = 4) -> pd.Series:
    """A média da mesma hora, no mesmo dia da semana, nas `semanas` semanas anteriores.
    Se faltar o preço de alguma dessas semanas, o resultado dessa hora fica em falta."""
    return sum(deslocar(precos, HORAS_SEMANA * i) for i in range(1, semanas + 1)) / semanas
