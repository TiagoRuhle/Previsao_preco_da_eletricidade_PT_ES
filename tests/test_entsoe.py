from datetime import date

import pandas as pd

from src.ingest.entsoe import cortar_periodo, para_horario_utc, periodo_mes


def serie_15min():
    """Duas horas de preços de 15 em 15 minutos, em hora de Lisboa."""
    indice = pd.date_range("2026-01-01 00:00", periods=8, freq="15min", tz="Europe/Lisbon")
    return pd.Series([10.0, 20.0, 30.0, 40.0, 1.0, 1.0, 1.0, 1.0], index=indice)


def test_horario_faz_a_media():
    """Testa que a função para_horario_utc faz a média de 4 períodos de 15 minutos."""
    serie = serie_15min()
    resultado = para_horario_utc(serie)
    esperado = pd.Series(
        [25.0, 1.0], index=pd.date_range("2026-01-01 00:00", periods=2, freq="h", tz="UTC")
    )
    pd.testing.assert_series_equal(resultado, esperado)


def test_horario_em_utc():
    """Testa que a função para_horario_utc converte o índice para UTC."""
    serie = serie_15min()
    resultado = para_horario_utc(serie)
    assert str(resultado.index.tz) == "UTC"


def test_cortar_exclui_o_fim():
    """Testa que a função cortar_periodo exclui o fim do período."""
    serie = serie_15min()
    inicio = pd.Timestamp("2026-01-01 00:00", tz="Europe/Lisbon")
    fim = pd.Timestamp("2026-01-01 01:00", tz="Europe/Lisbon")
    resultado = cortar_periodo(serie, inicio, fim)
    esperado = serie.iloc[:4]
    pd.testing.assert_series_equal(resultado, esperado)


def test_cortar_compara_fusos_diferentes():
    # 23:00 de 31/1 em Lisboa é 00:00 de 1/2 em Madrid: pertence ao mês seguinte
    indice = pd.DatetimeIndex([pd.Timestamp("2025-01-31 23:00", tz="Europe/Lisbon")])
    serie = pd.Series([137.18], index=indice)
    inicio = pd.Timestamp("2025-01-01 00:00", tz="Europe/Madrid")
    fim = pd.Timestamp("2025-02-01 00:00", tz="Europe/Madrid")
    assert len(cortar_periodo(serie, inicio, fim)) == 0


def test_periodo_mes_passado():
    inicio, fim = periodo_mes(2025, 1, hoje=date(2026, 12, 7))
    assert inicio == pd.Timestamp("2025-01-01", tz="Europe/Madrid")
    assert fim == pd.Timestamp("2025-02-01", tz="Europe/Madrid")


def test_periodo_mes_atual():
    inicio, fim = periodo_mes(2026, 12, hoje=date(2026, 12, 7))
    assert inicio == pd.Timestamp("2026-12-01", tz="Europe/Madrid")
    assert fim == pd.Timestamp("2026-12-07", tz="Europe/Madrid")


def test_periodo_dezembro_passa_para_janeiro():
    inicio, fim = periodo_mes(2025, 12, hoje=date(2026, 1, 7))
    assert inicio == pd.Timestamp("2025-12-01", tz="Europe/Madrid")
    assert fim == pd.Timestamp("2026-01-01", tz="Europe/Madrid")


def test_periodo_mes_em_utc():
    inicio, _ = periodo_mes(2025, 1, hoje=date(2026, 12, 7))
    assert inicio.tz_convert("UTC") == pd.Timestamp("2024-12-31 23:00", tz="UTC")


def test_periodo_mes_futuro():
    assert periodo_mes(2026, 12, hoje=date(2025, 1, 7)) is None


def test_periodo_mes_dia_1_sem_dados():
    # no dia 1 ainda não há nenhum dia completo do mês
    assert periodo_mes(2026, 12, hoje=date(2026, 12, 1)) is None
