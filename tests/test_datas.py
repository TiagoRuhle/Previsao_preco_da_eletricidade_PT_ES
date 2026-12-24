from datetime import date

import pandas as pd

from src.datas import hoje_em_madrid


def test_hoje_em_madrid_a_meio_do_dia():
    assert hoje_em_madrid(pd.Timestamp("2026-12-24 09:00", tz="UTC")) == date(2026, 12, 24)


def test_hoje_em_madrid_quando_em_utc_ainda_e_ontem():
    # Às 23h30 UTC de 31/12, em Madrid já é 1 de janeiro.
    assert hoje_em_madrid(pd.Timestamp("2026-12-31 23:30", tz="UTC")) == date(2027, 1, 1)


def test_hoje_em_madrid_devolve_uma_date():
    assert isinstance(hoje_em_madrid(), date)
