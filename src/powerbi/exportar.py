"""Exporta as tabelas do modelo em estrela para o relatório do Power BI, em hora de Madrid."""

import pandas as pd

from src.config import ALVO, FEATURES, FUSO, RAIZ

PASTA = RAIZ / "data" / "powerbi"
MESES = [
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
]
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


def factos_horas(features: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por hora: a data e a hora em Madrid, e os valores dessa hora."""
    madrid = features["time"].dt.tz_convert(FUSO)
    return pd.DataFrame(
        {
            "data": madrid.dt.normalize().dt.tz_localize(None),
            "hora": madrid.dt.hour,
            "preco": features[ALVO],
            "consumo_pt": features["consumo_pt"],
            "consumo_es": features["consumo_es"],
            "vento": features["vento"],
            "sol": features["sol"],
            "temperatura": features["temperatura"],
        }
    )


def dim_data(features: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por dia de Madrid, com o calendário."""
    madrid = features["time"].dt.tz_convert(FUSO)
    dias = pd.DataFrame(
        {
            "data": madrid.dt.normalize().dt.tz_localize(None),
            "feriado_pt": features["feriado_pt"],
            "feriado_es": features["feriado_es"],
        }
    ).drop_duplicates("data")

    dias["ano"] = dias["data"].dt.year
    dias["mes"] = dias["data"].dt.month
    dias["nome_mes"] = dias["mes"].map(lambda m: MESES[m - 1])
    dia = dias["data"].dt.day_of_week
    dias["num_dia_semana"] = dia + 1  # 1 à segunda, 7 ao domingo
    dias["dia_semana"] = dia.map(lambda d: DIAS[d])
    dias["fim_de_semana"] = dia >= 5
    return dias


def periodo_do_dia(hora: int) -> str:
    """madrugada (0-6h), manhã (7-12h), tarde (13-19h) ou noite (20-23h)."""
    if hora <= 6:
        return "madrugada"
    if hora <= 12:
        return "manhã"
    if hora <= 19:
        return "tarde"

    return "noite"


def dim_hora() -> pd.DataFrame:
    """As 24 horas, com o período do dia."""
    horas = pd.DataFrame({"hora": range(24)})
    horas["periodo"] = horas["hora"].map(periodo_do_dia)
    horas["ordem_periodo"] = horas["periodo"].map(
        {"madrugada": 1, "manhã": 2, "tarde": 3, "noite": 4}
    )
    return horas


if __name__ == "__main__":
    features = pd.read_parquet(FEATURES)
    PASTA.mkdir(parents=True, exist_ok=True)
    factos_horas(features).to_parquet(PASTA / "factos_horas.parquet", index=False)
    dim_data(features).to_parquet(PASTA / "dim_data.parquet", index=False)
    dim_hora().to_parquet(PASTA / "dim_hora.parquet", index=False)
    print(f"Tabelas exportadas para {PASTA}")
