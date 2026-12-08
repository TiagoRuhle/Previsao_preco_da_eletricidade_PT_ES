import pandas as pd

from src.validation.mercado import validar_mes

INICIO = pd.Timestamp("2025-01-01", tz="Europe/Madrid")
FIM = pd.Timestamp("2025-01-02", tz="Europe/Madrid")  # um só dia: 24 horas


def dia_valido():
    """Um dia completo e correto: 24 horas, preços e consumos normais."""
    horas = pd.date_range(INICIO, FIM, freq="h", inclusive="left").tz_convert("UTC")
    return pd.DataFrame({"time": horas, "preco": 100.0, "consumo_previsto": 5000.0, "pais": "PT"})


def test_dia_valido_sem_problemas():
    assert validar_mes(dia_valido(), INICIO, FIM) == []


def test_hora_em_falta():
    df = dia_valido().drop(index=5)
    problemas = validar_mes(df, INICIO, FIM)
    assert "1 horas em falta" in problemas


def test_hora_duplicada():
    df = pd.concat([dia_valido(), dia_valido().iloc[:2]])
    problemas = validar_mes(df, INICIO, FIM)
    assert "2 horas duplicadas" in problemas


def test_preco_em_falta():
    df = dia_valido()
    df.loc[3, "preco"] = None
    problemas = validar_mes(df, INICIO, FIM)
    assert "1 valores em falta em preco" in problemas


def test_preco_impossivel():
    df = dia_valido()
    df.loc[3, "preco"] = 9999
    problemas = validar_mes(df, INICIO, FIM)
    assert "1 preços acima de 4000" in problemas


def test_consumo_impossivel():
    df = dia_valido()
    df.loc[3, "consumo_previsto"] = 0
    problemas = validar_mes(df, INICIO, FIM)
    assert "1 valores de consumo <= 0" in problemas
