from datetime import date

import pandas as pd

from src.ingest.meteo import ficheiro_completo, periodo_ano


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
    
    
def test_periodo_ano_passado():
    inicio, fim = periodo_ano(2024, hoje=date(2026, 12, 6))
    assert inicio == date(2024, 1, 1)
    assert fim == date(2024, 12, 31)


def test_periodo_ano_atual():
    inicio, fim = periodo_ano(2026, hoje=date(2026, 12, 6))
    assert inicio == date(2026, 1, 1)
    assert fim == date(2026, 11, 29)  # hoje - 7 dias
    
    
def test_periodo_logo_apos_viragem():
    # a 3 de janeiro, os últimos dias de dezembro ainda não estão disponíveis
    inicio, fim = periodo_ano(2026, hoje=date(2027, 1, 3))
    assert inicio == date(2026, 1, 1)
    assert fim == date(2026, 12, 27)


def test_periodo_ano_ja_completo():
    # a partir de 7 de janeiro, o ano anterior já está completo
    _, fim = periodo_ano(2026, hoje=date(2027, 1, 7))
    assert fim == date(2026, 12, 31)
    

def test_periodo_ano_sem_dados():
    # a 3 de janeiro ainda não há nenhum dado do ano novo
    assert periodo_ano(2027, hoje=date(2027, 1, 3)) is None