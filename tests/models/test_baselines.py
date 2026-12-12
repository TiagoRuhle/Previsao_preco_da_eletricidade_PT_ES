import pandas as pd

from src.models.baselines import igual_a_ontem, igual_semana_passada, media_semanas


def precos_falsos():
    """Três semanas de preços horários, com valor igual ao número da hora (0, 1, 2…).
    Assim, o preço de há N horas é sempre o valor atual menos N."""
    horas = pd.date_range("2025-01-01", periods=21 * 24, freq="h", tz="UTC")
    return pd.Series(range(len(horas)), index=horas, dtype=float)


def valor_na_hora(serie, preco_atual, precos):
    """O valor da `serie` na hora em que o preço original é `preco_atual`."""
    hora = precos[precos == preco_atual].index[0]
    return serie[hora]


def test_igual_a_ontem():
    precos = precos_falsos()
    resultado = igual_a_ontem(precos)
    assert valor_na_hora(resultado, 100, precos) == 76  # 100 − 24


def test_primeiro_dia_sem_valor():
    resultado = igual_a_ontem(precos_falsos())
    assert resultado.iloc[:24].isna().all()
    assert not pd.isna(resultado.iloc[24])  # a partir da 25.ª hora já há valor


def test_igual_semana_passada():
    precos = precos_falsos()
    resultado = igual_semana_passada(precos)
    assert valor_na_hora(resultado, 200, precos) == 32  # 200 − 168


def test_media_semanas():
    precos = precos_falsos()
    resultado = media_semanas(precos, semanas=2)
    assert valor_na_hora(resultado, 400, precos) == (232 + 64) / 2  # 400 − 168 e 400 − 336


def test_deslocar_com_hora_em_falta():
    precos = precos_falsos().drop(precos_falsos().index[50])  # desaparece a hora com preço 50
    resultado = igual_a_ontem(precos)
    assert valor_na_hora(resultado, 100, precos) == 76  # depois do buraco, continua certo


def test_media_semanas_com_semana_em_falta():
    precos = precos_falsos().drop(precos_falsos().index[232])  # falta a semana anterior à hora 400
    resultado = media_semanas(precos, semanas=2)
    assert pd.isna(valor_na_hora(resultado, 400, precos))


def test_baselines_nao_alteram_os_precos():
    precos = precos_falsos()
    antes = precos.copy()
    igual_a_ontem(precos)
    igual_semana_passada(precos)
    media_semanas(precos, 2)
    pd.testing.assert_series_equal(precos, antes)
