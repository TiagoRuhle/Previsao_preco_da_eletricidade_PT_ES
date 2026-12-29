import pandas as pd

from src.config import FUSO
from src.powerbi.exportar import dim_data, factos_horas, periodo_do_dia


def features_de(inicio: str, fim: str) -> pd.DataFrame:
    """Features mínimas, uma linha por hora de Madrid entre `inicio` e `fim` (exclusive)."""
    horas = pd.date_range(inicio, fim, freq="h", inclusive="left", tz=FUSO).tz_convert("UTC")
    return pd.DataFrame(
        {
            "time": horas,
            "preco": 100.0,
            "consumo_pt": 5000.0,
            "consumo_es": 30000.0,
            "vento": 10.0,
            "sol": 0.0,
            "temperatura": 15.0,
            "feriado_pt": False,
            "feriado_es": False,
        }
    )


def test_periodo_do_dia_nas_fronteiras():
    assert periodo_do_dia(6) == "madrugada"
    assert periodo_do_dia(7) == "manhã"
    assert periodo_do_dia(12) == "manhã"
    assert periodo_do_dia(13) == "tarde"
    assert periodo_do_dia(19) == "tarde"
    assert periodo_do_dia(20) == "noite"


def test_factos_horas_usa_o_dia_de_madrid_na_mudanca_de_hora():
    features = features_de("2026-03-29", "2026-03-30")

    factos = factos_horas(features)

    assert len(factos) == 23
    assert (factos["data"] == pd.Timestamp("2026-03-29")).all()


def test_dim_data_tem_uma_linha_por_dia():
    features = features_de("2026-01-01", "2026-01-08")

    dias = dim_data(features)

    assert len(dias) == 7
    assert dias.loc[dias["data"] == pd.Timestamp("2026-01-03"), "fim_de_semana"].item()
