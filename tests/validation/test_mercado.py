from datetime import date

import pandas as pd

from src.config import FUSO
from src.validation.mercado import ficheiros_em_falta, meses_esperados, validar_mes

INICIO = pd.Timestamp("2025-01-01", tz=FUSO)
FIM = pd.Timestamp("2025-01-02", tz=FUSO)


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


def test_meses_esperados_ano_atual():
    meses = meses_esperados(["PT"], 2026, hoje=date(2026, 3, 15))
    assert meses == ["PT_2026-01", "PT_2026-02", "PT_2026-03"]


def test_meses_esperados_dia_1():
    meses = meses_esperados(["PT"], 2026, hoje=date(2026, 3, 1))
    assert meses == ["PT_2026-01", "PT_2026-02"]


def test_meses_esperados_dois_paises():
    meses = meses_esperados(["PT", "ES"], 2026, hoje=date(2026, 3, 15))
    assert meses == [
        "PT_2026-01",
        "PT_2026-02",
        "PT_2026-03",
        "ES_2026-01",
        "ES_2026-02",
        "ES_2026-03",
    ]


def test_ficheiros_em_falta():
    esperados = ["PT_2026-01", "PT_2026-02"]
    existentes = ["PT_2026-01"]
    assert ficheiros_em_falta(esperados, existentes) == ["PT_2026-02"]


def test_ficheiros_a_mais_sao_ignorados():
    esperados = ["PT_2026-01"]
    existentes = ["PT_2026-01", "PT_2026-02"]  # um ficheiro que existe mas não era esperado
    assert ficheiros_em_falta(esperados, existentes) == []  # não se queixa do ficheiro a mais


def test_precos_em_falta_depois_do_sem_preco_desde_sao_aceites():
    # Das 20h em diante, os preços ainda não foram publicados: é normal.
    df = dia_valido()
    df.loc[20:, "preco"] = float("nan")
    sem_preco_desde = df.loc[20, "time"]
    assert validar_mes(df, INICIO, FIM, sem_preco_desde=sem_preco_desde) == []


def test_precos_em_falta_antes_do_sem_preco_desde_sao_um_problema():
    # O mesmo dia, mas agora os preços só podem faltar a partir das 21h:
    # o das 20h devia existir.
    df = dia_valido()
    df.loc[20:, "preco"] = float("nan")
    sem_preco_desde = df.loc[21, "time"]
    assert validar_mes(df, INICIO, FIM, sem_preco_desde=sem_preco_desde) == [
        "1 valores em falta em preco"
    ]


def test_meses_esperados_no_fim_do_ano_inclui_janeiro():
    # A 31 de dezembro, a execução diária já pede o 1 de janeiro.
    meses = meses_esperados(["PT"], 2026, hoje=date(2026, 12, 31), dias_a_frente=2)
    assert "PT_2027-01" in meses
