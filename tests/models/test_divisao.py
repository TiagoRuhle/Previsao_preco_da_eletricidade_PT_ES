import pandas as pd

from src.models.divisao import dobras_mensais, separar_teste

FUSO = "Europe/Madrid"
INICIO = pd.Timestamp("2025-01-01", tz=FUSO)
FIM = pd.Timestamp("2025-12-01", tz=FUSO)


def tabela_falsa():
    """Uma linha por dia, de 1 de dezembro de 2024 a 31 de janeiro de 2026."""
    dias = pd.date_range("2024-12-01", "2026-01-31", freq="D", tz=FUSO)
    return pd.DataFrame({"time": dias.tz_convert("UTC")})


def test_teste_comeca_em_dezembro():
    desenvolvimento, teste = separar_teste(tabela_falsa())
    assert teste["time"].min() == pd.Timestamp("2025-12-01", tz=FUSO)
    assert desenvolvimento["time"].max() == pd.Timestamp("2025-11-30", tz=FUSO)


def test_teste_e_desenvolvimento_nao_se_sobrepoem():
    tabela = tabela_falsa()
    desenvolvimento, teste = separar_teste(tabela)
    assert set(desenvolvimento["time"]).isdisjoint(set(teste["time"]))
    assert len(desenvolvimento) + len(teste) == len(tabela_falsa())


def test_numero_de_dobras():
    tabela = tabela_falsa()
    dobras = dobras_mensais(tabela["time"], INICIO, FIM)
    n_dobras = len(dobras_mensais(tabela["time"], INICIO, FIM))
    assert n_dobras == 11


def test_treino_sempre_antes_da_validacao():
    tabela = tabela_falsa()
    dobras = dobras_mensais(tabela["time"], INICIO, FIM)
    for treino, validacao in dobras:
        assert tabela["time"][treino].max() < tabela["time"][validacao].min()


def test_validacao_e_um_mes():
    tabela = tabela_falsa()
    _, validacao = dobras_mensais(tabela["time"], INICIO, FIM)[0]
    dias = tabela["time"][validacao]
    assert dias.min() == pd.Timestamp("2025-01-01", tz=FUSO)
    assert dias.max() == pd.Timestamp("2025-01-31", tz=FUSO)
