import pandas as pd

from src.features.modelo import preco_passado


def precos_falsos(inicio: str, horas: int) -> pd.Series:
    """Preços horários em UTC, em que o valor de cada hora é a sua posição: 0, 1, 2, ..."""
    indice = pd.date_range(inicio, periods=horas, freq="h", tz="UTC")
    return pd.Series(range(horas), index=indice, dtype=float)


def test_preco_passado_normal():
    precos = precos_falsos("2025-03-01", 10 * 24)
    resultado = preco_passado(precos, 24)
    assert resultado.iloc[50] == 26  # 50 − 24
    assert pd.isna(resultado.iloc[0])  # não há preço de há 24 horas


def test_preco_passado_mudanca_de_hora():
    # Na mudança para a hora de inverno, o dia 26/10/2025 tem 25 horas em Madrid.
    # A última hora (22:00 UTC) menos 24 horas cai na primeira hora do próprio dia.
    precos = precos_falsos("2025-10-25", 3 * 24)
    resultado = preco_passado(precos, 24)
    ultima_hora_do_dia_26 = pd.Timestamp("2025-10-26 22:00", tz="UTC")
    assert pd.isna(resultado.loc[ultima_hora_do_dia_26])


def test_preco_passado_dia_seguinte_a_mudanca():
    # A primeira hora do dia 27 menos 24 horas cai no dia 26: um dia anterior, por isso tem valor.
    precos = precos_falsos("2025-10-25", 3 * 24)
    resultado = preco_passado(precos, 24)
    primeira_hora_do_dia_27 = pd.Timestamp("2025-10-26 23:00", tz="UTC")
    assert resultado.loc[primeira_hora_do_dia_27] == 23
