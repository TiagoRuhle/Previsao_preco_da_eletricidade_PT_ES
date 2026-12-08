import pandas as pd

from src.features.tabela_horario import alinhar_com_o_mercado, meteo_largo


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