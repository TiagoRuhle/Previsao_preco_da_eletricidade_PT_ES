import pandas as pd

from src.models.baselines import deslocar
from src.models.divisao import FUSO


def preco_passado(precos: pd.Series, horas: int) -> pd.Series:
    """O preço de há `horas` horas, mas só se for de um dia (de Madrid) anterior ao da hora
    prevista. Caso contrário, fica em falta: o preço desse dia ainda não seria conhecido."""
    deslocado = deslocar(precos, horas)
    dia_previsto = precos.index.tz_convert(FUSO).normalize()
    dia_origem = (precos.index - pd.Timedelta(hours=horas)).tz_convert(FUSO).normalize()
    return deslocado.where(dia_origem < dia_previsto)
