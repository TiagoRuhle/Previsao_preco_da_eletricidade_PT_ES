import numpy as np
import pandas as pd
import pytest

from src.config import FUSO
from src.models.prever import (
    DadosEmFalta,
    horas_do_dia,
    linhas_do_dia,
    prever_dia,
    verificar_previsoes,
)

DIA = pd.Timestamp("2025-03-30", tz=FUSO)  # o último dos 30 dias


def features_falsas() -> pd.DataFrame:
    """30 dias de março de 2025, com um preço que segue a hora. O último dia não tem preço,
    como as horas de amanhã de manhã."""
    horas = pd.date_range("2025-03-01", "2025-03-31", freq="h", inclusive="left", tz=FUSO)
    hora = horas.hour.to_numpy()
    f = pd.DataFrame(
        {
            "time": horas.tz_convert("UTC"),
            "hora_es": hora,
            "vento": np.arange(len(horas)) % 7,
            "mes": 3,
            "consumo_pt": 5000.0,
            "feriado_pt": False,
            "preco": 50.0 + hora,
        }
    )
    f.loc[f["time"] >= DIA, "preco"] = np.nan
    return f


def previsoes_de(dia: pd.Timestamp) -> pd.DataFrame:
    """Previsões completas e certas das duas versões para todas as horas de `dia`."""
    horas = horas_do_dia(dia)
    return pd.DataFrame(
        {
            "time": list(horas) * 2,
            "versao": ["v1"] * len(horas) + ["v2"] * len(horas),
            "previsto": 100.0,
        }
    )


def test_linhas_do_dia_da_as_horas_do_dia():
    tempos, X = linhas_do_dia(features_falsas(), DIA)
    # O 30 de março de 2025 é o dia da mudança para a hora de verão: tem 23 horas.
    assert len(tempos) == 23
    assert len(X) == 23
    # O X tem as mesmas colunas que o treino: sem o time, o alvo e as features sem uso.
    for coluna in ["time", "preco", "mes", "consumo_pt", "feriado_pt"]:
        assert coluna not in X.columns


def test_prever_dia_da_uma_previsao_por_hora_e_versao():
    f = features_falsas()
    previsoes = prever_dia(f, f, DIA)
    # 23 horas (a mudança de hora), para cada uma das duas versões.
    assert len(previsoes) == 2 * 23
    assert set(previsoes["versao"]) == {"v1", "v2"}
    # E nenhuma previsão em falta.
    assert previsoes["previsto"].notna().all()


def test_prever_dia_nao_usa_os_precos_do_dia():
    de_manha = features_falsas()
    de_tarde = features_falsas()
    de_tarde.loc[de_tarde["time"] >= DIA, "preco"] = 999.0  # os preços do dia já publicados

    antes = prever_dia(de_manha, de_manha, DIA)
    depois = prever_dia(de_tarde, de_tarde, DIA)
    pd.testing.assert_frame_equal(antes, depois)


def test_prever_dia_sem_features_da_dados_em_falta():
    f = features_falsas()  # de 1 a 30 de março de 2025
    fora = pd.Timestamp("2025-04-05", tz=FUSO)
    with pytest.raises(DadosEmFalta):
        prever_dia(f, f, fora)


def test_horas_do_dia_nas_mudancas_de_hora():
    # Em 2026, a hora muda a 29 de março (23 horas) e a 25 de outubro (25 horas).
    assert len(horas_do_dia(pd.Timestamp("2026-03-29", tz=FUSO))) == 23
    assert len(horas_do_dia(pd.Timestamp("2026-10-25", tz=FUSO))) == 25
    assert len(horas_do_dia(pd.Timestamp("2026-12-27", tz=FUSO))) == 24


def test_verificar_previsoes_completas_nao_da_erro():
    # Previsões certas para o 30/03/2025, um dia de 23 horas: não pode dar erro.
    previsoes = previsoes_de(DIA)
    verificar_previsoes(previsoes, DIA)


def test_verificar_previsoes_com_hora_em_falta_da_dados_em_falta():
    # A v1 sem a primeira hora: os dados ainda não estão completos.
    sem_uma_hora = previsoes_de(DIA).iloc[1:]

    with pytest.raises(DadosEmFalta):
        verificar_previsoes(sem_uma_hora, DIA)


def test_verificar_previsoes_com_hora_repetida_da_erro():
    # A primeira hora da v1 aparece duas vezes.
    previsoes = previsoes_de(DIA)
    com_repetida = pd.concat([previsoes, previsoes.iloc[:1]], ignore_index=True)

    with pytest.raises(ValueError):
        verificar_previsoes(com_repetida, DIA)


def test_verificar_previsoes_com_previsao_em_falta_da_erro():
    # A primeira previsão da v1 em falta.
    previsoes = previsoes_de(DIA)
    previsoes.loc[0, "previsto"] = np.nan

    with pytest.raises(ValueError):
        verificar_previsoes(previsoes, DIA)
