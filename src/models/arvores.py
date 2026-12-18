import pandas as pd
from lightgbm import LGBMRegressor

from src.models.divisao import FUSO
from src.models.linear import ALVO, ENTRADA
from src.models.metricas import mae, melhoria, rmse
from src.models.validacao import validar

INICIO_TREINO = pd.Timestamp("2023-01-01", tz=FUSO)
SEM_USO = ["mes", "consumo_pt", "feriado_pt"]
PARAMETROS = {"learning_rate": 0.05, "n_estimators": 200}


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


def criar_lightgbm(**parametros) -> LGBMRegressor:
    """Um LightGBM com os hiperparâmetros dados (os outros ficam nos valores por omissão),
    com a semente 0 e sem mensagens, a não ser que se peça outra coisa."""
    escolhidos = {"random_state": 0, "verbose": -1, **parametros}
    return LGBMRegressor(**escolhidos)


def criar_escolhido() -> LGBMRegressor:
    """O LightGBM escolhido na afinação (passo 32)."""
    return criar_lightgbm(**PARAMETROS)


if __name__ == "__main__":
    features = pd.read_parquet(ENTRADA)
    tempos, X, y = preparar(features)
    resultado = validar(tempos, X, y, criar_modelo=criar_escolhido)
    comuns = resultado.dropna(subset=["ontem"])

    mae_modelo = mae(comuns["real"], comuns["previsto"])
    mae_ontem = mae(comuns["real"], comuns["ontem"])
    rmse_modelo = rmse(comuns["real"], comuns["previsto"])
    rmse_ontem = rmse(comuns["real"], comuns["ontem"])
    ganho = melhoria(mae_modelo, mae_ontem)

    print(f"Horas previstas: {len(resultado)}, comparadas: {len(comuns)}")
    print(f"LightGBM: MAE {mae_modelo:.2f}, RMSE {rmse_modelo:.2f}")
    print(f"Igual a ontem:    MAE {mae_ontem:.2f}, RMSE {rmse_ontem:.2f}")
    print(f"Melhoria: {ganho:.1%}")
