"""Os locais da meteorologia, lidos do config/locais.csv: acrescentar um local é acrescentar
uma linha a esse ficheiro, sem mudar o código."""

from pathlib import Path

import pandas as pd

from src.config import LOCAIS_CSV


def ler_locais(caminho: Path = LOCAIS_CSV) -> dict[str, tuple[float, float]]:
    """Os locais, no mesmo formato do antigo LOCAIS: {nome: (latitude, longitude)}."""
    df = pd.read_csv(caminho)
    return dict(zip(df["nome"], zip(df["latitude"], df["longitude"], strict=True), strict=True))
