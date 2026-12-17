import pandas as pd
from lightgbm import LGBMRegressor

from src.models.linear import ALVO, ENTRADA
from src.models.metricas import mae, melhoria, rmse
from src.models.validacao import validar


def preparar(features: pd.DataFrame) -> tuple[pd.Series, pd.DataFrame, pd.Series]:
    """Prepara a tabela de features para as árvores: só separa as horas, o X e o y.
    As árvores aceitam valores em falta e as categorias como números."""
    com_alvo = features.dropna(subset=[ALVO])
    tempos = com_alvo["time"]
    y = com_alvo[ALVO]
    X = com_alvo.drop(columns=["time", ALVO])
    return tempos, X, y


def criar_lightgbm() -> LGBMRegressor:
    """Um LightGBM com os parâmetros por omissão, uma semente fixa e sem mensagens."""
    return LGBMRegressor(random_state=0, verbose=-1)


if __name__ == "__main__":
    features = pd.read_parquet(ENTRADA)
    tempos, X, y = preparar(features)
    resultado = validar(tempos, X, y, criar_modelo=criar_lightgbm)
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
