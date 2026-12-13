import pandas as pd

from src.features.modelo import dia_de_madrid, media_7_dias, media_dia_anterior, preco_passado
from src.models.divisao import FUSO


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


def precos_por_dia(inicio: str, dias: int) -> pd.Series:
    """Preços horários em UTC, em que todas as horas do mesmo dia de Madrid valem o número do
    dia: 0 no primeiro dia, 1 no segundo..."""
    primeira_hora = pd.Timestamp(inicio, tz=FUSO)
    fim = primeira_hora + pd.DateOffset(days=dias)
    indice = pd.date_range(primeira_hora, fim, freq="h", inclusive="left").tz_convert("UTC")
    dias_de_madrid = dia_de_madrid(indice)
    numero_do_dia = (dias_de_madrid - dias_de_madrid[0]).days
    return pd.Series(numero_do_dia, index=indice, dtype=float)


def test_media_dia_anterior_normal():
    # Preparar: 5 dias de março (sem mudança de hora). O dia 1/3 vale 0, o 2/3 vale 1, ...
    precos = precos_por_dia("2025-03-01", 5)
    resultado = media_dia_anterior(precos)
    meio_dia_do_dia_3 = pd.Timestamp("2025-03-04 12:00", tz=FUSO)
    assert resultado.loc[meio_dia_do_dia_3] == 2
    meio_dia_do_dia_0 = pd.Timestamp("2025-03-01 12:00", tz=FUSO)
    assert pd.isna(resultado.loc[meio_dia_do_dia_0])


def test_media_dia_anterior_mudanca_de_hora():
    precos = precos_por_dia("2025-10-24", 5)
    resultado = media_dia_anterior(precos)
    ultima_hora_do_dia_26 = pd.Timestamp("2025-10-26 22:00", tz="UTC")
    primeira_hora_do_dia_27 = pd.Timestamp("2025-10-26 23:00", tz="UTC")
    assert resultado.loc[ultima_hora_do_dia_26] == 1
    assert resultado.loc[primeira_hora_do_dia_27] == 2


def test_media_7_dias():
    precos = precos_por_dia("2025-03-01", 10)
    resultado = media_7_dias(precos)
    meio_dia_do_dia_7 = pd.Timestamp("2025-03-08 12:00", tz=FUSO)
    assert resultado.loc[meio_dia_do_dia_7] == 3


def test_media_7_dias_sem_dias_suficientes():
    precos = precos_por_dia("2025-03-01", 10)
    resultado = media_7_dias(precos)
    meio_dia_do_dia_6 = pd.Timestamp("2025-03-07 12:00", tz=FUSO)
    assert pd.isna(resultado.loc[meio_dia_do_dia_6])
