"""A execução diária: atualiza os dados até amanhã e prevê o dia seguinte com as duas versões."""

import subprocess
import sys

import pandas as pd

from src.config import FEATURES, FEATURES_PREVISTA, FUSO
from src.models.prever import prever_dia

# Os passos do pipeline, pela ordem em que têm de correr.
PASSOS = [
    "src.ingest.mercado",
    "src.ingest.meteo",
    "src.ingest.meteo_prevista",
    "src.validation.mercado",
    "src.features.tabela_horario",
    "src.features.modelo",
]


def correr(modulo: str) -> None:
    """Corre um passo do pipeline. Se falhar, pára tudo (check=True)."""
    print(f"=== {modulo}", flush=True)
    subprocess.run([sys.executable, "-m", modulo], check=True)


def dia_a_prever(agora: pd.Timestamp) -> pd.Timestamp:
    """O dia seguinte ao de `agora`, em Madrid, à meia-noite. O `agora` pode vir em qualquer fuso
    (o GitHub Actions corre em UTC): o que conta é a data em Madrid."""
    return agora.tz_convert(FUSO).normalize() + pd.DateOffset(days=1)


if __name__ == "__main__":
    for modulo in PASSOS:
        correr(modulo)

    dia = dia_a_prever(pd.Timestamp.now(tz="UTC"))
    previsoes = prever_dia(pd.read_parquet(FEATURES), pd.read_parquet(FEATURES_PREVISTA), dia)
    print(f"\nPrevisões para {dia.date()}:")
    print(previsoes.pivot(index="time", columns="versao", values="previsto").round(1))