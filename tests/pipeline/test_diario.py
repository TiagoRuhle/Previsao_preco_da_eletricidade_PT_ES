import numpy as np
import pandas as pd

from src.config import FUSO
from src.pipeline.diario import (
    dia_a_prever,
    guardar_previsoes,
    guardar_reais,
    ja_previsto,
    pode_guardar,
)


def previsoes_falsas(dia: str, previsto: float) -> pd.DataFrame:
    """As previsões das duas versões para a meia-noite (UTC) de `dia`, todas com o mesmo valor."""
    hora = pd.Timestamp(f"{dia} 00:00", tz="UTC")
    return pd.DataFrame(
        {
            "feita_em": hora - pd.Timedelta(hours=14),
            "time": [hora, hora],
            "versao": ["v1", "v2"],
            "previsto": [previsto, previsto],
        }
    )


def features_com_precos(precos: dict[str, float]) -> pd.DataFrame:
    """Features mínimas: uma linha por hora (em UTC), com o preço (que pode estar em falta)."""
    return pd.DataFrame(
        {
            "time": pd.to_datetime(list(precos), utc=True),
            "preco": list(precos.values()),
        }
    )


def test_dia_a_prever_a_meio_do_dia():
    agora = pd.Timestamp("2026-12-22 09:00", tz="UTC")
    assert dia_a_prever(agora) == pd.Timestamp("2026-12-23", tz=FUSO)


def test_dia_a_prever_quando_ja_e_o_dia_seguinte_em_madrid():
    # Às 23h30 UTC de 31/12, em Madrid já é 1 de janeiro: amanhã é dia 2.
    agora = pd.Timestamp("2026-12-31 23:30", tz="UTC")
    assert dia_a_prever(agora) == pd.Timestamp("2027-01-02", tz=FUSO)


def test_dia_a_prever_na_noite_da_mudanca_de_hora():
    # Às 23h30 UTC de 28/3, em Madrid já é dia 29 (ainda na hora de inverno): amanhã é dia 30.
    agora = pd.Timestamp("2026-03-28 23:30", tz="UTC")
    assert dia_a_prever(agora) == pd.Timestamp("2026-03-30", tz=FUSO)


def test_guardar_previsoes_nunca_reescreve_as_antigas(tmp_path):
    caminho = tmp_path / "previsoes.csv"
    guardar_previsoes(previsoes_falsas("2026-12-23", 100.0), caminho)

    # A mesma hora e versão, com outro valor (como se o script corresse outra vez à tarde).
    acrescentadas = guardar_previsoes(previsoes_falsas("2026-12-23", 999.0), caminho)

    assert acrescentadas == 0
    guardadas = pd.read_csv(caminho)
    assert guardadas["previsto"].tolist() == [100.0, 100.0]


def test_guardar_previsoes_cria_o_ficheiro(tmp_path):
    # Preparar: um caminho numa pasta vazia, onde o ficheiro ainda não existe.
    caminho = tmp_path / "previsoes.csv"

    # Executar: guardar as previsões de um dia.
    acrescentadas = guardar_previsoes(previsoes_falsas("2026-12-23", 100.0), caminho)

    # Verificar: as 2 previsões (uma por versão) foram acrescentadas, e o ficheiro foi criado.
    assert acrescentadas == 2
    assert caminho.exists()
    assert len(pd.read_csv(caminho)) == 2


def test_guardar_previsoes_acrescenta_um_dia_novo(tmp_path):
    caminho = tmp_path / "previsoes.csv"
    guardar_previsoes(previsoes_falsas("2026-12-23", 100.0), caminho)

    acrescentadas = guardar_previsoes(previsoes_falsas("2027-01-01", 100.0), caminho)

    assert acrescentadas == 2
    assert len(pd.read_csv(caminho)) == 4


def test_pode_guardar_antes_das_11_em_madrid():
    # No inverno, 9h59 UTC são 10h59 em Madrid.
    assert pode_guardar(pd.Timestamp("2026-12-24 09:59", tz="UTC"))


def test_nao_pode_guardar_as_11_em_madrid():
    # No inverno, 10h00 UTC são 11h00 em Madrid: já não conta.
    assert not pode_guardar(pd.Timestamp("2026-12-24 10:00", tz="UTC"))


def test_nao_pode_guardar_no_verao_a_mesma_hora_utc():
    # No verão, 9h59 UTC já são 11h59 em Madrid.
    assert not pode_guardar(pd.Timestamp("2026-07-15 09:59", tz="UTC"))


def test_ja_previsto_sem_ficheiro(tmp_path):
    dia = pd.Timestamp("2026-12-27", tz=FUSO)
    assert not ja_previsto(tmp_path / "previsoes.csv", dia)


def test_ja_previsto_com_o_dia_no_ficheiro(tmp_path):
    dia = pd.Timestamp("2026-12-27", tz=FUSO)
    hora = pd.Timestamp("2026-12-27 10:00", tz="UTC")
    caminho = tmp_path / "previsoes.csv"
    pd.DataFrame({"time": [hora]}).to_csv(caminho, index=False)
    assert ja_previsto(caminho, dia)


def test_ja_previsto_so_com_outro_dia(tmp_path):
    dia = pd.Timestamp("2026-12-27", tz=FUSO)
    hora = pd.Timestamp("2026-12-26 22:00", tz="UTC")
    caminho = tmp_path / "previsoes.csv"
    pd.DataFrame({"time": [hora]}).to_csv(caminho, index=False)
    assert not ja_previsto(caminho, dia)


def test_guardar_reais_sem_previsoes_nao_faz_nada(tmp_path):
    # sem previsoes.csv: devolve 0, e o reais.csv não é criado
    previsoes = tmp_path / "previsoes.csv"
    reais = tmp_path / "reais.csv"
    features = features_com_precos(
        {
            "2026-12-23 00:00": 80.0,
            "2026-12-24 00:00": np.nan,
            "2026-12-25 00:00": 40.0,
        }
    )
    acrescentadas = guardar_reais(features, previsoes, reais)
    assert acrescentadas == 0
    assert not reais.exists()


def test_guardar_reais_so_guarda_horas_previstas_com_preco(tmp_path):
    # Preparar: previsões para 23/12 e 24/12 (à meia-noite UTC).
    previsoes = tmp_path / "previsoes.csv"
    guardar_previsoes(previsoes_falsas("2026-12-23", 100.0), previsoes)
    guardar_previsoes(previsoes_falsas("2026-12-24", 100.0), previsoes)
    # E as features: o 23 tem preço, o 24 ainda não, o 25 tem preço mas não foi previsto.
    features = features_com_precos(
        {
            "2026-12-23 00:00": 80.0,
            "2026-12-24 00:00": np.nan,
            "2026-12-25 00:00": 40.0,
        }
    )
    reais = tmp_path / "reais.csv"

    acrescentadas = guardar_reais(features, previsoes, reais)

    # Verificar: só o 23 entrou, com o preço certo.
    assert acrescentadas == 1
    guardados = pd.read_csv(reais)
    assert guardados["preco"].tolist() == [80.0]


def test_guardar_reais_nao_repete_horas(tmp_path):
    # Preparar: a hora de 23/12 foi prevista, e o preço já saiu.
    previsoes = tmp_path / "previsoes.csv"
    guardar_previsoes(previsoes_falsas("2026-12-23", 100.0), previsoes)
    features = features_com_precos({"2026-12-23 00:00": 80.0})
    reais = tmp_path / "reais.csv"

    # Executar: duas vezes, como se o script corresse duas vezes no mesmo dia.
    guardar_reais(features, previsoes, reais)
    acrescentadas = guardar_reais(features, previsoes, reais)

    # Verificar: a segunda não acrescentou nada, e o preço está lá uma só vez.
    assert acrescentadas == 0
    assert pd.read_csv(reais)["preco"].tolist() == [80.0]
