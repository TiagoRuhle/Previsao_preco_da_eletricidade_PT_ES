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
