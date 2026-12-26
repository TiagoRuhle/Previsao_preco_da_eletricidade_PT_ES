import pandas as pd

from src.config import FUSO
from src.pipeline.diario import dia_a_prever, guardar_previsoes, ja_previsto, pode_guardar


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
