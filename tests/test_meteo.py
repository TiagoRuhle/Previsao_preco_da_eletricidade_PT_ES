import pandas as pd

from src.ingest.meteo import ficheiro_completo


def criar_parquet(caminho, ultima_hora):
    """Cria um parquet pequeno cuja coluna time acaba em `ultima_hora`."""
    horas = pd.date_range("2025-12-30", ultima_hora, freq="h", tz="UTC")
    pd.DataFrame({"time": horas}).to_parquet(caminho, index=False)


def test_ficheiro_inexistente(tmp_path):
    assert not ficheiro_completo(tmp_path / "nao_existe.parquet", 2025)


def test_ficheiro_incompleto(tmp_path):
    caminho = tmp_path / "meteo_2025.parquet"
    criar_parquet(caminho, "2025-12-31 22:00")
    assert not ficheiro_completo(caminho, 2025)


def test_ficheiro_completo(tmp_path):
    caminho = tmp_path / "meteo_2025.parquet"
    criar_parquet(caminho, "2025-12-31 23:00")
    assert ficheiro_completo(caminho, 2025)