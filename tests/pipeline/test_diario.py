import pandas as pd

from src.config import FUSO
from src.pipeline.diario import dia_a_prever


def test_dia_a_prever_a_meio_do_dia():
    agora = pd.Timestamp("2026-12-22 09:00", tz="UTC")
    assert dia_a_prever(agora) == pd.Timestamp("2026-12-23", tz=FUSO)


def test_dia_a_prever_quando_ja_e_o_dia_seguinte_em_madrid():
    # Às 23h30 UTC de 31/12, em Madrid já é 1 de janeiro: amanhã é dia 2.
    agora = pd.Timestamp("2026-12-31 23:30", tz="UTC")
    assert dia_a_prever(agora) == pd.Timestamp("2027-01-02", tz=FUSO)


def test_dia_a_prever_na_noite_da_mudanca_de_hora():
    # Às 23h30 UTC de 28/3, em Madrid já é dia 29 (ainda na hora de inverno): amanhã é dia 30.
    agora = pd.Timestamp("2026-03-28 23:30", tz="UTC")
    assert dia_a_prever(agora) == pd.Timestamp("2026-03-30", tz=FUSO)