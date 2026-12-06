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
    

def test_espanha_sem_feriado_ao_domingo_exemplo():
    # 12/10/2025 (Fiesta Nacional) calhou a um domingo e não conta como nacional
    df = feriados_pais("ES")
    assert not (df["data"] == date(2025, 10, 12)).any()
    # em 2026 calhou a uma segunda-feira, por isso aparece
    assert (df["data"] == date(2026, 10, 12)).any()


def test_espanha_nenhum_feriado_ao_domingo():
    # regra geral: em nenhum ano há feriados nacionais espanhóis ao domingo
    df = feriados_pais("ES")
    domingos = [d for d in df["data"] if d.weekday() == 6]
    assert domingos == []


def test_portugal_mantem_feriados_ao_domingo():
    # ao contrário de Espanha, em Portugal os feriados ficam no dia em que calham
    df = feriados_pais("PT")
    domingos = [d for d in df["data"] if d.weekday() == 6]
    assert len(domingos) > 0