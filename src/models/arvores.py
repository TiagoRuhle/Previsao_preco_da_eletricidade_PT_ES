import pandas as pd
from lightgbm import LGBMRegressor

from src.config import ALVO, FEATURES, FEATURES_PREVISTA, FUSO
from src.models.divisao import INICIO_TESTE
from src.models.metricas import mae, melhoria, rmse
from src.models.validacao import validar

# A versão 1: treina e prevê com a meteorologia prevista, desde o primeiro dia completo das
# previsões guardadas (notebook 11).
INICIO_TREINO = pd.Timestamp("2024-02-18", tz=FUSO)
SEM_USO = ["mes", "consumo_pt", "feriado_pt"]
PARAMETROS = {"learning_rate": 0.05, "n_estimators": 200}

# A versão 2 (notebook 15): treina desde 2021, para ver a crise de 2022 e os preços altos.
# Como não há previsões meteorológicas guardadas antes de 2024, treina com a meteorologia real
# e prevê com a prevista (a experiência A do notebook 12 mostrou que dá o mesmo resultado).
INICIO_TREINO_V2 = pd.Timestamp("2021-01-01", tz=FUSO)

# O fim do período avaliado: depois da última hora dos dados.
FIM_DOS_DADOS = pd.Timestamp("2027-01-01", tz=FUSO)


def preparar(
    features: pd.DataFrame,
    inicio_treino: pd.Timestamp = INICIO_TREINO,
    sem_uso: list[str] = SEM_USO,
) -> tuple[pd.Series, pd.DataFrame, pd.Series]:
    """Prepara a tabela de features para as árvores: fica com as horas desde o início do treino,
    tira as features sem uso, e separa as horas, o X e o y.
    As árvores aceitam valores em falta e as categorias como números."""
    com_alvo = features.dropna(subset=[ALVO])
    recentes = com_alvo[com_alvo["time"] >= inicio_treino]
    tempos = recentes["time"]
    y = recentes[ALVO]
    X = recentes.drop(columns=["time", ALVO, *sem_uso])
    return tempos, X, y


def preparar_v2(
    real: pd.DataFrame, prevista: pd.DataFrame
) -> tuple[pd.Series, pd.DataFrame, pd.Series, pd.DataFrame]:
    """Prepara a versão 2: o X de treino com a meteorologia real, e o X de previsão com a
    prevista, os dois desde o INICIO_TREINO_V2 e com as mesmas horas.
    Devolve as horas, o X de treino, o y e o X de previsão."""
    tempos, X, y = preparar(real, inicio_treino=INICIO_TREINO_V2)
    tempos_p, X_previsao, _ = preparar(prevista, inicio_treino=INICIO_TREINO_V2)
    if not tempos.equals(tempos_p):
        raise ValueError("As tabelas com a meteorologia real e a prevista não têm as mesmas horas")
    return tempos, X, y, X_previsao


def criar_lightgbm(**parametros) -> LGBMRegressor:
    """Um LightGBM com os hiperparâmetros dados (os outros ficam nos valores por omissão),
    com a semente 0 e sem mensagens, a não ser que se peça outra coisa."""
    escolhidos = {"random_state": 0, "verbose": -1, **parametros}
    return LGBMRegressor(**escolhidos)


def criar_escolhido() -> LGBMRegressor:
    """O LightGBM escolhido na afinação (passo 32)."""
    return criar_lightgbm(**PARAMETROS)


def resumir(nome: str, resultado: pd.DataFrame) -> None:
    """Escreve o erro do modelo e do igual a ontem, nas horas em que a baseline tem valor."""
    comuns = resultado.dropna(subset=["ontem"])
    mae_modelo = mae(comuns["real"], comuns["previsto"])
    mae_ontem = mae(comuns["real"], comuns["ontem"])
    rmse_modelo = rmse(comuns["real"], comuns["previsto"])
    rmse_ontem = rmse(comuns["real"], comuns["ontem"])
    ganho = melhoria(mae_modelo, mae_ontem)

    print(f"{nome} ({len(comuns)} horas)")
    print(f"  LightGBM:      MAE {mae_modelo:.2f}, RMSE {rmse_modelo:.2f}")
    print(f"  Igual a ontem: MAE {mae_ontem:.2f}, RMSE {rmse_ontem:.2f}")
    print(f"  Melhoria: {ganho:.1%}")


if __name__ == "__main__":
    real = pd.read_parquet(FEATURES)
    prevista = pd.read_parquet(FEATURES_PREVISTA)

    tempos, X, y = preparar(prevista)
    resumir("Versão 1, validação (2025)", validar(tempos, X, y, criar_escolhido))
    resumir(
        "Versão 1, 2026",
        validar(tempos, X, y, criar_escolhido, inicio=INICIO_TESTE, fim=FIM_DOS_DADOS),
    )

    tempos, X, y, X_previsao = preparar_v2(real, prevista)
    resumir(
        "Versão 2, 2026",
        validar(
            tempos,
            X,
            y,
            criar_escolhido,
            X_previsao=X_previsao,
            inicio=INICIO_TESTE,
            fim=FIM_DOS_DADOS,
        ),
    )
