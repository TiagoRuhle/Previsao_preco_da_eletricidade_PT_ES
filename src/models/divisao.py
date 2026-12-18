import pandas as pd

from src.config import FUSO

INICIO_TESTE = pd.Timestamp("2025-12-01", tz=FUSO)
INICIO_VALIDACAO = pd.Timestamp("2025-01-01", tz=FUSO)


def separar_teste(tabela: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Divide a tabela em (desenvolvimento, teste), pela hora local de Madrid.
    O desenvolvimento é tudo antes de INICIO_TESTE; o teste é tudo a partir daí."""
    antes = tabela["time"] < INICIO_TESTE
    return tabela[antes], tabela[~antes]


def dobras_mensais(
    tempos: pd.Series, inicio: pd.Timestamp, fim: pd.Timestamp
) -> list[tuple[pd.Series, pd.Series]]:
    """Uma dobra por mês entre `inicio` e `fim` (exclusivo).
    Cada dobra é um par (máscara de treino, máscara de validação):
    - treino: todas as horas antes do início do mês;
    - validação: as horas desse mês."""
    dobras = []
    for mes in pd.date_range(inicio, fim, freq="MS", inclusive="left"):
        inicio_mes = mes
        fim_mes = mes + pd.DateOffset(months=1)
        treino = tempos < inicio_mes
        validacao = (tempos >= inicio_mes) & (tempos < fim_mes)
        dobras.append((treino, validacao))
    return dobras
