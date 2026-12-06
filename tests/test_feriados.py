from datetime import date

from src.ingest.feriados import ANOS, feriados_pais


def test_portugal_tem_13_feriados_por_ano():
    df = feriados_pais("PT")
    por_ano = df.groupby(df["data"].map(lambda d: d.year)).size()
    assert (por_ano == 13).all()
    assert len(por_ano) == len(ANOS)
    
    
def test_colunas():
    df = feriados_pais("PT")
    assert set(df.columns) == {"data", "nome", "pais"}
    
    
def test_coluna_pais_preenchida():
    df = feriados_pais("ES")
    assert (df["pais"] == "ES").all()
    
    
def test_25_de_abril_presente():
    df = feriados_pais("PT")
    assert (df["data"] == date(2025, 4, 25)).any()
    
    
def test_espanha_sem_feriado_ao_domingo():
    # 12/10/2025 (Fiesta Nacional) calhou a um domingo e não conta como nacional
    df = feriados_pais("ES")
    assert not (df["data"] == date(2025, 10, 12)).any()
    assert (df["data"] == date(2026, 10, 12)).any()  # 2026: segunda-feira