import pandas as pd
import pytest

from src.features.tabela_horario import (
    alinhar_com_o_mercado,
    juntar,
    meteo_largo,
    preencher_hora_isolada,
)


def meteo_falsa():
    """2 horas × 2 locais, em formato longo, como no Open-Meteo."""
    horas = pd.to_datetime(["2025-01-01 12:00", "2025-01-01 13:00"], utc=True)
    return pd.DataFrame(
        {
            "time": list(horas) * 2,
            "local": ["lisboa", "lisboa", "porto", "porto"],
            "temperature_2m": [10.0, 11.0, 8.0, 9.0],
            "wind_speed_100m": [20.0, 21.0, 30.0, 31.0],
            "precipitation": [0.0, 0.5, 1.0, 1.5],
            "shortwave_radiation": [400.0, 500.0, 300.0, 350.0],
        }
    )


def test_meteo_largo_colunas():
    meteo = meteo_falsa()
    largo = meteo_largo(meteo)
    assert set(largo.columns) == {
        "time",
        "temperature_2m_lisboa",
        "temperature_2m_porto",
        "wind_speed_100m_lisboa",
        "wind_speed_100m_porto",
        "precipitation_lisboa",
        "precipitation_porto",
        "shortwave_radiation_lisboa",
        "shortwave_radiation_porto",
    }
    assert len(largo) == 2
    assert largo.loc[0, "temperature_2m_porto"] == 8.0


def valor(df, hora, local, coluna):
    """O valor de uma coluna para uma hora UTC e um local."""
    hora = pd.Timestamp(hora, tz="UTC")
    return df[(df["time"] == hora) & (df["local"] == local)][coluna].iloc[0]


def test_radiacao_passa_para_a_hora_de_inicio():
    alinhado = alinhar_com_o_mercado(meteo_falsa())
    assert valor(alinhado, "2025-01-01 12:00", "lisboa", "shortwave_radiation") == 500.0


def test_temperatura_nao_muda():
    alinhado = alinhar_com_o_mercado(meteo_falsa())
    assert valor(alinhado, "2025-01-01 13:00", "lisboa", "temperature_2m") == 11.0


def test_ultima_hora_sem_radiacao():
    """A última hora fica sem radiação, porque o valor viria da hora seguinte, que não existe."""
    alinhado = alinhar_com_o_mercado(meteo_falsa())
    assert pd.isna(valor(alinhado, "2025-01-01 13:00", "lisboa", "shortwave_radiation"))


def mercado_falso():
    horas = pd.to_datetime(["2025-01-01 12:00", "2025-01-01 13:00"], utc=True)
    return pd.DataFrame(
        {
            "time": list(horas) * 2,
            "pais": ["PT", "PT", "ES", "ES"],
            "preco": [100.0, 110.0, 101.0, 111.0],
            "consumo_previsto": [5000.0, 5100.0, 25000.0, 25100.0],
        }
    )


def calendario_falso():
    horas = pd.to_datetime(["2025-01-01 12:00", "2025-01-01 13:00"], utc=True)
    return pd.DataFrame({"time": horas, "feriado_pt": [True, True]})


def test_juntar_numero_de_linhas():
    mercado = mercado_falso()
    meteo = meteo_falsa()
    calendario = calendario_falso()
    tabela = juntar(mercado, meteo, calendario)
    assert len(tabela) == 4


def test_juntar_meteo_igual_nos_dois_paises():
    """A meteorologia é a mesma para PT e ES, mas o mercado é diferente."""
    mercado = mercado_falso()
    meteo = meteo_falsa()
    calendario = calendario_falso()
    tabela = juntar(mercado, meteo, calendario)
    assert (
        tabela.loc[tabela["pais"] == "PT", "temperature_2m_lisboa"].iloc[0]
        == tabela.loc[tabela["pais"] == "ES", "temperature_2m_lisboa"].iloc[0]
    )


def test_juntar_recusa_calendario_duplicado():
    """O calendário deve ter uma linha por hora, não duas."""
    mercado = mercado_falso()
    meteo = meteo_falsa()
    calendario = pd.concat([calendario_falso(), calendario_falso()])
    with pytest.raises(pd.errors.MergeError):
        juntar(mercado, meteo, calendario)


def test_preenche_uma_hora():
    """Preenche uma hora isolada, com valor na hora anterior e na seguinte."""
    serie = pd.Series([10.0, None, 30.0])
    preenchida = preencher_hora_isolada(serie)
    assert preenchida.tolist() == [10.0, 20.0, 30.0]


def test_nao_preenche_duas_horas():
    """Um buraco de duas horas seguidas não é preenchido."""
    preenchida = preencher_hora_isolada(pd.Series([10.0, None, None, 40.0]))
    assert preenchida.isna().tolist() == [False, True, True, False]


def test_nao_preenche_as_pontas():
    """Não preenche a primeira hora, porque não há hora anterior."""
    preenchida = preencher_hora_isolada(pd.Series([None, 20.0, 30.0]))
    assert preenchida.isna().tolist() == [True, False, False]
