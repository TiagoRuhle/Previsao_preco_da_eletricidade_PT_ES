from datetime import date

import pandas as pd
import pytest
import requests
from entsoe.exceptions import NoMatchingDataError

from src.config import FUSO
from src.ingest.mercado import (
    com_tentativas,
    cortar_periodo,
    descarregar_mes,
    ficheiro_completo,
    para_horario_utc,
    periodo_mes,
)


def serie_15min():
    """Duas horas de preços de 15 em 15 minutos, em hora de Lisboa."""
    indice = pd.date_range("2026-01-01 00:00", periods=8, freq="15min", tz="Europe/Lisbon")
    return pd.Series([10.0, 20.0, 30.0, 40.0, 1.0, 1.0, 1.0, 1.0], index=indice)


def erro_http(codigo):
    """Cria um erro HTTP falso com o código indicado."""
    resposta = requests.Response()
    resposta.status_code = codigo
    return requests.exceptions.HTTPError(response=resposta)


def funcao_que_falha(vezes, codigo=599):
    """Devolve uma função que falha `vezes` vezes e depois devolve 'ok'.
    Conta quantas vezes foi chamada em `chamadas`."""
    chamadas = []

    def funcao():
        chamadas.append(1)
        if len(chamadas) <= vezes:
            raise erro_http(codigo)
        return "ok"

    return funcao, chamadas


def criar_parquet(caminho, ultima_hora, preco=50.0):
    """Cria um parquet pequeno cuja coluna time acaba em `ultima_hora`, com os preços dados."""
    horas = pd.date_range("2025-12-30", ultima_hora, freq="h", tz="UTC")
    pd.DataFrame({"time": horas, "preco": preco}).to_parquet(caminho, index=False)


class ClienteFalso:
    """Imita o cliente da ENTSO-E: consumo de 1000 em todas as horas, e preços de 50,
    ou nenhum preço (como de manhã, para amanhã)."""

    def __init__(self, com_precos: bool):
        self.com_precos = com_precos

    def query_load_forecast(self, pais, start, end):
        horas = pd.date_range(start, end, freq="h", inclusive="left")
        return pd.DataFrame({"Forecasted Load": 1000.0}, index=horas)

    def query_day_ahead_prices(self, pais, start, end):
        if not self.com_precos:
            raise NoMatchingDataError
        horas = pd.date_range(start, end, freq="h", inclusive="left")
        return pd.Series(50.0, index=horas)


def test_horario_faz_a_media():
    """Testa que a função para_horario_utc faz a média de 4 períodos de 15 minutos."""
    serie = serie_15min()
    resultado = para_horario_utc(serie)
    esperado = pd.Series(
        [25.0, 1.0], index=pd.date_range("2026-01-01 00:00", periods=2, freq="h", tz="UTC")
    )
    pd.testing.assert_series_equal(resultado, esperado)


def test_horario_em_utc():
    """Testa que a função para_horario_utc converte o índice para UTC."""
    serie = serie_15min()
    resultado = para_horario_utc(serie)
    assert str(resultado.index.tz) == "UTC"


def test_cortar_exclui_o_fim():
    """Testa que a função cortar_periodo exclui o fim do período."""
    serie = serie_15min()
    inicio = pd.Timestamp("2026-01-01 00:00", tz="Europe/Lisbon")
    fim = pd.Timestamp("2026-01-01 01:00", tz="Europe/Lisbon")
    resultado = cortar_periodo(serie, inicio, fim)
    esperado = serie.iloc[:4]
    pd.testing.assert_series_equal(resultado, esperado)


def test_cortar_compara_fusos_diferentes():
    # 23:00 de 31/1 em Lisboa é 00:00 de 1/2 em Madrid: pertence ao mês seguinte
    indice = pd.DatetimeIndex([pd.Timestamp("2025-01-31 23:00", tz="Europe/Lisbon")])
    serie = pd.Series([137.18], index=indice)
    inicio = pd.Timestamp("2025-01-01 00:00", tz=FUSO)
    fim = pd.Timestamp("2025-02-01 00:00", tz=FUSO)
    assert len(cortar_periodo(serie, inicio, fim)) == 0


def test_periodo_mes_passado():
    inicio, fim = periodo_mes(2025, 1, hoje=date(2026, 12, 7))
    assert inicio == pd.Timestamp("2025-01-01", tz=FUSO)
    assert fim == pd.Timestamp("2025-02-01", tz=FUSO)


def test_periodo_mes_atual():
    inicio, fim = periodo_mes(2026, 12, hoje=date(2026, 12, 7))
    assert inicio == pd.Timestamp("2026-12-01", tz=FUSO)
    assert fim == pd.Timestamp("2026-12-07", tz=FUSO)


def test_periodo_dezembro_passa_para_janeiro():
    inicio, fim = periodo_mes(2025, 12, hoje=date(2026, 1, 7))
    assert inicio == pd.Timestamp("2025-12-01", tz=FUSO)
    assert fim == pd.Timestamp("2026-01-01", tz=FUSO)


def test_periodo_mes_em_utc():
    inicio, _ = periodo_mes(2025, 1, hoje=date(2026, 12, 7))
    assert inicio.tz_convert("UTC") == pd.Timestamp("2024-12-31 23:00", tz="UTC")


def test_periodo_mes_futuro():
    assert periodo_mes(2026, 12, hoje=date(2025, 1, 7)) is None


def test_periodo_mes_dia_1_sem_dados():
    # no dia 1 ainda não há nenhum dia completo do mês
    assert periodo_mes(2026, 12, hoje=date(2026, 12, 1)) is None


def test_tentativas_sucesso_a_primeira():
    esperas = []
    funcao, chamadas = funcao_que_falha(0)
    resultado = com_tentativas(funcao, dormir=esperas.append)
    assert resultado == "ok"
    assert len(chamadas) == 1
    assert esperas == []  # não houve espera, porque não houve falha


def test_tentativas_recupera_de_erro_do_servidor():
    esperas = []
    funcao, chamadas = funcao_que_falha(2)
    resultado = com_tentativas(funcao, dormir=esperas.append)
    assert resultado == "ok"
    assert len(chamadas) == 3
    assert esperas == [10, 20]


def test_tentativas_desiste_ao_fim():
    esperas = []
    funcao, chamadas = funcao_que_falha(10)
    with pytest.raises(requests.exceptions.HTTPError):
        com_tentativas(funcao, dormir=esperas.append)
    assert len(chamadas) == 4
    assert esperas == [10, 20, 40]  # sem uma quarta espera depois da última tentativa


def test_tentativas_nao_repete_erro_do_cliente():
    esperas = []
    funcao, chamadas = funcao_que_falha(10, codigo=401)
    with pytest.raises(requests.exceptions.HTTPError) as info:
        com_tentativas(funcao, dormir=esperas.append)
    assert info.value.response.status_code == 401
    assert len(chamadas) == 1
    assert esperas == []


def test_mercado_ficheiro_completo(tmp_path):
    caminho = tmp_path / "PT_2025-12.parquet"
    fim = pd.Timestamp("2026-01-01", tz=FUSO)  # = 2025-12-31 23:00 UTC
    criar_parquet(caminho, "2025-12-31 22:00")  # a última hora antes do fim
    assert ficheiro_completo(caminho, fim)


def test_mercado_ficheiro_incompleto(tmp_path):
    caminho = tmp_path / "PT_2025-12.parquet"
    fim = pd.Timestamp("2026-01-01", tz=FUSO)
    criar_parquet(caminho, "2025-12-31 21:00")
    assert not ficheiro_completo(caminho, fim)


def test_mercado_ficheiro_inexistente(tmp_path):
    fim = pd.Timestamp("2026-01-01", tz=FUSO)
    assert not ficheiro_completo(tmp_path / "nao_existe.parquet", fim)


def test_periodo_mes_com_dias_a_frente():
    # A execução diária pede até ao fim de amanhã: hoje mais 2 dias.
    _, fim = periodo_mes(2026, 12, hoje=date(2026, 12, 7), dias_a_frente=2)
    assert fim == pd.Timestamp("2026-12-09", tz=FUSO)


def test_periodo_no_fim_do_ano_pede_o_primeiro_dia_de_janeiro():
    # A 31 de dezembro, amanhã é 1 de janeiro: o mês novo já tem um dia a pedir.
    inicio, fim = periodo_mes(2027, 1, hoje=date(2026, 12, 31), dias_a_frente=2)
    assert inicio == pd.Timestamp("2027-01-01", tz=FUSO)
    assert fim == pd.Timestamp("2027-01-02", tz=FUSO)


def test_descarregar_mes_sem_precos_guarda_o_consumo():
    inicio = pd.Timestamp("2027-01-01", tz=FUSO)
    fim = pd.Timestamp("2027-01-02", tz=FUSO)
    df = descarregar_mes(ClienteFalso(com_precos=False), "ES", inicio, fim)
    assert len(df) == 24
    assert (df["consumo_previsto"] == 1000.0).all()
    assert df["preco"].isna().all()


def test_descarregar_mes_com_precos():
    inicio = pd.Timestamp("2027-01-01", tz=FUSO)
    fim = pd.Timestamp("2027-01-02", tz=FUSO)
    df = descarregar_mes(ClienteFalso(com_precos=True), "ES", inicio, fim)
    assert (df["preco"] == 50.0).all()
    assert (df["consumo_previsto"] == 1000.0).all()


def test_mercado_ficheiro_com_precos_em_falta_esta_incompleto(tmp_path):
    # Chega à última hora, mas os preços da última hora faltam, e já deviam existir.
    caminho = tmp_path / "PT_2025-12.parquet"
    fim = pd.Timestamp("2026-01-01", tz=FUSO)
    criar_parquet(caminho, "2025-12-31 22:00")
    df = pd.read_parquet(caminho)
    df.loc[df.index[-1], "preco"] = float("nan")
    df.to_parquet(caminho, index=False)
    assert not ficheiro_completo(caminho, fim, sem_preco_desde=fim)


def test_mercado_ficheiro_sem_os_precos_de_amanha_esta_completo(tmp_path):
    # O preço em falta é de uma hora a partir do sem_preco_desde: ainda não foi publicado.
    caminho = tmp_path / "PT_2025-12.parquet"
    fim = pd.Timestamp("2026-01-01", tz=FUSO)
    criar_parquet(caminho, "2025-12-31 22:00")
    df = pd.read_parquet(caminho)
    df.loc[df.index[-1], "preco"] = float("nan")
    df.to_parquet(caminho, index=False)
    sem_preco_desde = pd.Timestamp("2025-12-31 22:00", tz="UTC")
    assert ficheiro_completo(caminho, fim, sem_preco_desde=sem_preco_desde)
