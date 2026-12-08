from datetime import date

import pandas as pd

from src.features.calendario import construir_calendario


def feriados_falsos():
    return pd.DataFrame(
        {
            "data": [date(2025, 4, 25), date(2025, 12, 25), date(2025, 12, 25)],
            "nome": ["Dia da Liberdade", "Natal", "Navidad"],
            "pais": ["PT", "PT", "ES"],
        }
    )


def linha(cal, hora_utc):
    """Devolve a linha do calendário para uma hora UTC."""
    return cal[cal["time"] == pd.Timestamp(hora_utc, tz="UTC")].iloc[0]


def test_numero_de_horas():
    cal = construir_calendario("2025-01-01 00:00", "2025-01-01 23:00", feriados_falsos())
    assert len(cal) == 24


def test_25_abril_comeca_as_23h_utc():
    # em abril Portugal está em UTC+1: a meia-noite de 25/4 em Lisboa são as 23:00 UTC de 24/4
    cal = construir_calendario("2025-04-24 00:00", "2025-04-26 23:00", feriados_falsos())
    assert not linha(cal, "2025-04-24 22:00")["feriado_pt"]
    assert linha(cal, "2025-04-24 23:00")["feriado_pt"]


def test_25_abril_acaba_as_22h_utc():
    cal = construir_calendario("2025-04-24 00:00", "2025-04-26 23:00", feriados_falsos())
    assert linha(cal, "2025-04-25 22:00")["feriado_pt"]
    assert not linha(cal, "2025-04-25 23:00")["feriado_pt"]


def test_natal_espanha_comeca_uma_hora_antes_de_portugal():
    cal = construir_calendario("2025-12-24 00:00", "2025-12-26 23:00", feriados_falsos())
    assert linha(cal, "2025-12-24 23:00")["feriado_es"]
    assert not linha(cal, "2025-12-24 23:00")["feriado_pt"]


def test_pascoa_2024_tem_23_horas():
    feriados = pd.DataFrame({"data": [date(2024, 3, 31)], "nome": ["Páscoa"], "pais": ["PT"]})
    cal = construir_calendario("2024-03-30 00:00", "2024-04-01 23:00", feriados)
    assert cal["feriado_pt"].sum() == 23
