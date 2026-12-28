import numpy as np
import pandas as pd

from src.config import FUSO
from src.painel.gerar import (
    com_baseline,
    erro_por_versao,
    erros_comparados,
    grafico_amanha,
    grafico_passado,
    imagem_amanha,
    juntar,
    ler_dados,
    pagina,
)


def juntas_de_um_dia(dia: str, preco: float) -> pd.DataFrame:
    """As 24 horas de um dia de Madrid (em UTC), para a v1 e a v2, com o mesmo preço real
    em todas as horas (ou em falta, com np.nan)."""
    horas = pd.date_range(dia, periods=24, freq="h", tz=FUSO).tz_convert("UTC")
    return pd.DataFrame(
        {
            "time": list(horas) * 2,  # as 24 horas, duas vezes
            "versao": ["v1"] * 24 + ["v2"] * 24,  # 24 linhas da v1, depois 24 da v2
            "previsto": [100.0] * 48,
            "preco": [preco] * 48,
            "feita_em": [pd.Timestamp("2026-12-27 07:23", tz="UTC")] * 48,
        }
    )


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


def test_ler_dados_sem_precos_reais(tmp_path):
    # Preparar: um previsoes.csv com uma hora e duas versões, e nenhum reais.csv
    # (o caso da primeira manhã).
    previsoes = tmp_path / "previsoes.csv"
    pd.DataFrame(
        {
            "time": ["2026-12-28 00:00:00+00:00", "2026-12-28 00:00:00+00:00"],
            "versao": ["v1", "v2"],
            "previsto": [90.0, 75.0],
        }
    ).to_csv(previsoes, index=False)

    juntas = ler_dados(previsoes, tmp_path / "reais.csv")

    # Verificar: as duas previsões lá estão, sem preço.
    assert len(juntas) == 2
    assert juntas["preco"].isna().all()


def test_grafico_amanha_tem_uma_linha_por_versao():
    juntas = juntas_de_um_dia("2026-12-28", np.nan)
    dia = pd.Timestamp("2026-12-28", tz=FUSO)

    fig = grafico_amanha(juntas, dia)

    # Duas linhas (v1 e v2), cada uma com as 24 horas do dia.
    assert len(fig.data) == 2
    assert [len(linha.x) for linha in fig.data] == [24, 24]


def test_grafico_passado_nao_mostra_horas_sem_preco():
    # Preparar: o dia 27 com preço real, e o dia 28 (amanhã) ainda sem.
    juntas = pd.concat(
        [juntas_de_um_dia("2026-12-27", 80.0), juntas_de_um_dia("2026-12-28", np.nan)],
        ignore_index=True,
    )

    fig = grafico_passado(juntas)

    # Três linhas (real, v1, v2), cada uma só com as 24 horas do dia 27.
    assert len(fig.data) == 3
    assert [len(linha.x) for linha in fig.data] == [24, 24, 24]


def test_pagina_sem_precos_reais():
    juntas = juntas_de_um_dia("2026-12-28", np.nan)

    html = pagina(juntas, pd.Timestamp("2026-12-27 08:00", tz="UTC"))

    assert "Ainda não há preços reais" in html


def test_com_baseline_usa_o_preco_de_24_horas_antes():
    juntas = pd.concat(
        [juntas_de_um_dia("2026-12-27", 80.0), juntas_de_um_dia("2026-12-28", 100.0)],
        ignore_index=True,
    )

    resultado = com_baseline(juntas)

    dia_27 = resultado.iloc[:48]
    dia_28 = resultado.iloc[48:]
    assert dia_27["ontem"].isna().all()
    assert (dia_28["ontem"] == 80.0).all()


def test_erros_comparados_usa_as_mesmas_horas():
    # Preparar: o dia 27 a 80 €/MWh e o dia 28 a 100; as duas versões preveem sempre 100.
    juntas = pd.concat(
        [juntas_de_um_dia("2026-12-27", 80.0), juntas_de_um_dia("2026-12-28", 100.0)],
        ignore_index=True,
    )

    mae, n_dias = erros_comparados(juntas)

    # Verificar: só o dia 28 conta (o 27 não tem "ontem"). Nesse dia, as versões acertam
    # (100 contra 100), e o "igual a ontem" erra 20 (80 contra 100).
    assert n_dias == 1
    assert mae["v1"] == 0.0
    assert mae["v2"] == 0.0
    assert mae["igual a ontem"] == 20.0


def test_pagina_mostra_as_datas_em_hora_de_madrid():
    juntas = juntas_de_um_dia("2026-12-28", np.nan)  # feita_em às 07:23 UTC

    html = pagina(juntas, pd.Timestamp("2026-12-27 08:00", tz="UTC"))

    assert "feitas a 27/12/2026 às 08:23" in html
    assert "atualizada a 27/12/2026 às 09:00" in html


def test_pagina_tem_a_pre_visualizacao_para_as_redes_sociais():
    juntas = juntas_de_um_dia("2026-12-28", np.nan)

    html = pagina(juntas, pd.Timestamp("2026-12-27 08:00", tz="UTC"))

    assert 'property="og:image"' in html
    assert "painel.png" in html


def test_imagem_amanha_tem_o_tamanho_das_pre_visualizacoes(tmp_path):
    juntas = juntas_de_um_dia("2026-12-28", np.nan)
    caminho = tmp_path / "painel.png"

    imagem_amanha(juntas, pd.Timestamp("2026-12-28", tz=FUSO), caminho)

    from PIL import Image

    assert Image.open(caminho).size == (1200, 627)
