"""As datas do projeto, sempre em hora de Madrid: o dia do mercado ibérico."""

from datetime import date

import pandas as pd

from src.config import FUSO


def hoje_em_madrid(agora: pd.Timestamp | None = None) -> date:
    """A data de hoje em Madrid. O `agora` serve para os testes; por omissão, é agora."""
    if agora is None:
        agora = pd.Timestamp.now(tz="UTC")
    return agora.tz_convert(FUSO).date()
