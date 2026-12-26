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

    return pd.concat(previsoes, ignore_index=True)
