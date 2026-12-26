import numpy as np
import pandas as pd

from src.painel.gerar import erro_por_versao, juntar


def test_juntar_mantem_as_horas_sem_preco():
    hora_1 = pd.Timestamp("2026-12-28 00:00", tz="UTC")
    hora_2 = pd.Timestamp("2026-12-28 01:00", tz="UTC")
    previsoes = pd.DataFrame(
        {"time": [hora_1, hora_2], "versao": ["v1", "v1"], "previsto": [90.0, 70.0]}
    )
    reais = pd.DataFrame({"time": [hora_1], "preco": [80.0]})

    juntas = juntar(previsoes, reais)

    assert len(juntas) == 2
    assert juntas["preco"].isna().tolist() == [False, True]


def test_erro_por_versao_faz_a_media_do_erro_absoluto():
    # Preparar: a tabela do exemplo, com uma hora ainda sem preço (tem de ficar de fora).
    juntas = pd.DataFrame(
        {
            "versao": ["v1", "v2", "v1", "v2", "v1"],
            "previsto": [90.0, 75.0, 70.0, 66.0, 50.0],
            "preco": [80.0, 80.0, 60.0, 60.0, np.nan],
        }
    )

    erro = erro_por_versao(juntas)

    # Verificar: v1 = (10 + 10) / 2, e v2 = (5 + 6) / 2.
    assert erro["v1"] == 10.0
    assert erro["v2"] == 5.5


def test_erro_por_versao_sem_precos_reais():
    # Preparar: há previsões, mas ainda nenhum preço real (o caso do primeiro dia).
    juntas = pd.DataFrame(
        {
            "versao": ["v1", "v2"],
            "previsto": [90.0, 75.0],
            "preco": [np.nan, np.nan],
        }
    )

    erro = erro_por_versao(juntas)

    assert erro.empty
