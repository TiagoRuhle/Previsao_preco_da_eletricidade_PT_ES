from datetime import date

import pandas as pd
import pytest

from src.ingest.meteo import ficheiro_completo, periodo_ano, resposta_para_df

# Locais só para os testes: não dependem do config/locais.csv.
LOCAIS = {"lisboa": (38.72, -9.14), "porto": (41.15, -8.61), "beja": (38.02, -7.86)}


def criar_parquet(caminho, ultima_hora, locais=LOCAIS):
    """Cria um parquet pequeno, em formato longo, cuja coluna time acaba em `ultima_hora`,
    com uma linha por hora e por local."""
    horas = pd.date_range("2025-12-30", ultima_hora, freq="h", tz="UTC")
    tabelas = [pd.DataFrame({"time": horas, "local": nome}) for nome in locais]
    pd.concat(tabelas, ignore_index=True).to_parquet(caminho, index=False)


def test_ficheiro_inexistente(tmp_path):
    assert not ficheiro_completo(tmp_path / "nao_existe.parquet", 2025, locais=LOCAIS)


def test_ficheiro_incompleto(tmp_path):
    caminho = tmp_path / "meteo_2025.parquet"
    criar_parquet(caminho, "2025-12-31 22:00")
    assert not ficheiro_completo(caminho, 2025, locais=LOCAIS)


def test_ficheiro_completo(tmp_path):
    caminho = tmp_path / "meteo_2025.parquet"
    criar_parquet(caminho, "2025-12-31 23:00")
    assert ficheiro_completo(caminho, 2025, locais=LOCAIS)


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


def resposta_falsa():
    """Imita a resposta do Open-Meteo: um dicionário por local, 2 horas cada.
    Cada local tem uma temperatura diferente (igual à sua posição em LOCAIS)."""
    return [
        {
            "hourly": {
                "time": ["2025-01-01T00:00", "2025-01-01T01:00"],
                "temperature_2m": [float(i), float(i)],
                "wind_speed_100m": [20.0, 21.0],
                "precipitation": [0.0, 0.5],
                "shortwave_radiation": [0.0, 0.0],
            }
        }
        for i, _ in enumerate(LOCAIS)
    ]


def test_resposta_numero_de_linhas():
    df = resposta_para_df(resposta_falsa(), locais=LOCAIS)
    assert len(df) == 2 * len(LOCAIS)


def test_resposta_colunas():
    df = resposta_para_df(resposta_falsa(), locais=LOCAIS)
    assert set(df.columns) == {
        "time",
        "temperature_2m",
        "wind_speed_100m",
        "precipitation",
        "shortwave_radiation",
        "local",
    }


def test_resposta_time_em_utc():
    df = resposta_para_df(resposta_falsa(), locais=LOCAIS)
    assert df["time"].dt.tz is not None
    assert str(df["time"].dt.tz) == "UTC"


def test_resposta_locais_pela_ordem():
    df = resposta_para_df(resposta_falsa(), locais=LOCAIS)
    assert list(df["local"].unique()) == list(LOCAIS.keys())
    assert (df["local"].value_counts() == 2).all()


def test_resposta_dados_no_local_certo():
    df = resposta_para_df(resposta_falsa(), locais=LOCAIS)
    porto = df[df["local"] == "porto"]
    assert (porto["temperature_2m"] == 1.0).all()


def test_resposta_com_local_em_falta_da_erro():
    resposta = resposta_falsa()[:-1]  # tira o último local
    with pytest.raises(ValueError):
        resposta_para_df(resposta, locais=LOCAIS)


def test_periodo_ano_ate_amanha():
    # Com atraso −1, o período vai até amanhã (a previsão para amanhã já existe).
    _, fim = periodo_ano(2026, hoje=date(2026, 12, 6), atraso=-1)
    assert fim == date(2026, 12, 7)


def test_periodo_ano_no_fim_do_ano_pede_o_dia_seguinte():
    # A 31 de dezembro, a previsão para amanhã já é do ano seguinte.
    inicio, fim = periodo_ano(2027, hoje=date(2026, 12, 31), atraso=-1)
    assert inicio == date(2027, 1, 1)
    assert fim == date(2027, 1, 1)


def test_ficheiro_sem_um_local_nao_esta_completo(tmp_path):
    # O ano chega ao fim, mas falta a beja (por exemplo, um local acrescentado ao
    # config/locais.csv depois de o ano ter sido descarregado): tem de ser descarregado outra vez.
    caminho = tmp_path / "meteo_2025.parquet"
    criar_parquet(caminho, "2025-12-31 23:00", locais={"lisboa": None, "porto": None})
    assert not ficheiro_completo(caminho, 2025, LOCAIS)
