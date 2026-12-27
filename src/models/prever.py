import pandas as pd

from src.config import ALVO
from src.models import arvores


class DadosEmFalta(Exception):
    """Ainda não há features para o dia a prever (por exemplo, o consumo de amanhã ainda não
    foi publicado). Não é um erro, tentar mais tarde."""


def linhas_do_dia(
    features: pd.DataFrame, dia: pd.Timestamp, sem_uso: list[str] = arvores.SEM_USO
) -> tuple[pd.Series, pd.DataFrame]:
    """As horas de um dia (de Madrid) e o X dessas horas, com as mesmas colunas do treino.
    Ao contrário do preparar, não tira as linhas sem alvo: servem para prever."""
    fim = dia + pd.DateOffset(days=1)
    no_dia = (features["time"] >= dia) & (features["time"] < fim)
    do_dia = features[no_dia]
    X = do_dia.drop(columns=["time", ALVO, *sem_uso])
    return do_dia["time"], X


def horas_do_dia(dia: pd.Timestamp) -> pd.DatetimeIndex:
    """As horas de um dia de Madrid, em UTC: 24, ou 23 e 25 nos dias da mudança de hora."""
    fim = dia + pd.DateOffset(days=1)
    return pd.date_range(dia, fim, freq="h", inclusive="left").tz_convert("UTC")


def verificar_previsoes(previsoes: pd.DataFrame, dia: pd.Timestamp) -> None:
    """Pára se as previsões de `dia` não estiverem completas e certas, antes de serem guardadas:
    DadosEmFalta se faltarem horas (é para tentar mais tarde), ValueError se houver horas
    repetidas ou previsões em falta (é uma avaria)."""
    esperadas = horas_do_dia(dia)
    for versao, linhas in previsoes.groupby("versao"):
        if linhas["time"].duplicated().any():
            raise ValueError(f"{versao}: há horas repetidas nas previsões de {dia.date()}.")
        if linhas["previsto"].isna().any():
            raise ValueError(f"{versao}: há previsões em falta para {dia.date()}.")
        if len(linhas) > len(esperadas):
            raise ValueError(
                f"{versao}: {len(linhas)} horas para um dia de {len(esperadas)} ({dia.date()})."
            )
        if len(linhas) < len(esperadas):
            raise DadosEmFalta(
                f"{versao}: {len(linhas)} de {len(esperadas)} horas de {dia.date()}."
            )


def prever_dia(real: pd.DataFrame, prevista: pd.DataFrame, dia: pd.Timestamp) -> pd.DataFrame:
    """Treina as duas versões com as horas anteriores a `dia`, e prevê as horas de `dia`.
    Devolve uma tabela com a hora, a versão e o preço previsto."""
    tempos_dia, X_dia = linhas_do_dia(prevista, dia)
    if X_dia.empty:
        raise DadosEmFalta(f"Não há features para {dia.date()}: as tabelas estão atualizadas?")

    previsoes = []

    # Versão 1: treina e prevê com a meteorologia prevista.
    tempos, X, y = arvores.preparar(prevista)
    antes = tempos < dia
    modelo = arvores.criar_escolhido().fit(X[antes], y[antes])
    previsoes.append(
        pd.DataFrame({"time": tempos_dia, "versao": "v1", "previsto": modelo.predict(X_dia)})
    )

    # Versão 2: treina com a meteorologia real desde 2021, prevê com a prevista.
    tempos, X, y, _ = arvores.preparar_v2(real, prevista)
    antes = tempos < dia
    modelo = arvores.criar_escolhido().fit(X[antes], y[antes])
    previsoes.append(
        pd.DataFrame({"time": tempos_dia, "versao": "v2", "previsto": modelo.predict(X_dia)})
    )

    resultado = pd.concat(previsoes, ignore_index=True)
    verificar_previsoes(resultado, dia)
    return resultado
