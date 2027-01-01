import pandas as pd
import pytest

from src.features.modelo import (
    LOCAIS_V1_V2,
    construir_features,
    dia_de_madrid,
    media_7_dias,
    media_dia_anterior,
    media_dos_locais,
    preco_passado,
    trocar_meteorologia,
)
from src.models.divisao import FUSO


def precos_falsos(inicio: str, horas: int) -> pd.Series:
    """Preços horários em UTC, em que o valor de cada hora é a sua posição: 0, 1, 2, ..."""
    indice = pd.date_range(inicio, periods=horas, freq="h", tz="UTC")
    return pd.Series(range(horas), index=indice, dtype=float)


def tabela_falsa(inicio: str, dias: int) -> pd.DataFrame:
    """Uma tabela horária com PT e ES, só com as colunas que a construir_features usa.
    Os preços de PT valem o número do dia; os de ES valem mais 1000, para se distinguirem."""
    precos = precos_por_dia(inicio, dias)
    partes = []
    for pais, extra, consumo in [("PT", 0, 100.0), ("ES", 1000, 500.0)]:
        partes.append(
            pd.DataFrame(
                {
                    "time": precos.index,
                    "pais": pais,
                    "preco": precos.to_numpy() + extra,
                    "consumo_previsto": consumo,
                    "hora_es": 0,
                    "dia_semana_es": 0,
                    "mes": 3,
                    "feriado_pt": False,
                    "feriado_es": False,
                    **meteo_larga_falsa(),
                }
            )
        )
    return pd.concat(partes, ignore_index=True)


def meteo_larga_falsa() -> dict[str, float]:
    """As colunas da meteorologia para os 7 pontos da v1 e da v2. Cada local vale a sua
    posição na lista (0 a 6), por isso as médias são 3 (vento), 300 (sol) e 13 (temperatura)."""
    colunas = {}
    for i, local in enumerate(LOCAIS_V1_V2):
        colunas[f"wind_speed_100m_{local}"] = float(i)
        colunas[f"shortwave_radiation_{local}"] = 100.0 * i
        colunas[f"temperature_2m_{local}"] = 10.0 + i
    return colunas


def features_com_meteo() -> pd.DataFrame:
    """Três horas de features, com a meteorologia antiga a 99, para se ver o que foi trocado."""
    return pd.DataFrame(
        {
            "time": pd.date_range("2025-03-01 12:00", periods=3, freq="h", tz="UTC"),
            "preco_24h": [1.0, 2.0, 3.0],
            "vento": 99.0,
            "sol": 99.0,
            "temperatura": 99.0,
            "preco": [10.0, 20.0, 30.0],
        }
    )


def meteo_falsa() -> pd.DataFrame:
    """Meteorologia no formato longo, com os 7 locais da v1 e da v2, para duas horas.
    Cada local tem vento e temperatura diferentes, para se ver que a média é usada."""
    horas = pd.date_range("2025-03-01 13:00", periods=2, freq="h", tz="UTC")
    partes = []
    for i, local in enumerate(LOCAIS_V1_V2):
        vento = float(i)
        temperatura = 10.0 + i
        partes.append(
            pd.DataFrame(
                {
                    "time": horas,
                    "local": local,
                    "temperature_2m": temperatura,
                    "wind_speed_100m": vento,
                    "precipitation": 0.0,
                    "shortwave_radiation": 0.0,
                }
            )
        )
    return pd.concat(partes, ignore_index=True)


def precos_por_dia(inicio: str, dias: int) -> pd.Series:
    """Preços horários em UTC, em que todas as horas do mesmo dia de Madrid valem o número do
    dia: 0 no primeiro dia, 1 no segundo..."""
    primeira_hora = pd.Timestamp(inicio, tz=FUSO)
    fim = primeira_hora + pd.DateOffset(days=dias)
    indice = pd.date_range(primeira_hora, fim, freq="h", inclusive="left").tz_convert("UTC")
    dias_de_madrid = dia_de_madrid(indice)
    numero_do_dia = (dias_de_madrid - dias_de_madrid[0]).days
    return pd.Series(numero_do_dia, index=indice, dtype=float)


def test_preco_passado_normal():
    precos = precos_falsos("2025-03-01", 10 * 24)
    resultado = preco_passado(precos, 24)
    assert resultado.iloc[50] == 26  # 50 − 24
    assert pd.isna(resultado.iloc[0])  # não há preço de há 24 horas


def test_preco_passado_mudanca_de_hora():
    # Na mudança para a hora de inverno, o dia 26/10/2025 tem 25 horas em Madrid.
    # A última hora (22:00 UTC) menos 24 horas cai na primeira hora do próprio dia.
    precos = precos_falsos("2025-10-25", 3 * 24)
    resultado = preco_passado(precos, 24)
    ultima_hora_do_dia_26 = pd.Timestamp("2025-10-26 22:00", tz="UTC")
    assert pd.isna(resultado.loc[ultima_hora_do_dia_26])


def test_preco_passado_dia_seguinte_a_mudanca():
    # A primeira hora do dia 27 menos 24 horas cai no dia 26: um dia anterior, por isso tem valor.
    precos = precos_falsos("2025-10-25", 3 * 24)
    resultado = preco_passado(precos, 24)
    primeira_hora_do_dia_27 = pd.Timestamp("2025-10-26 23:00", tz="UTC")
    assert resultado.loc[primeira_hora_do_dia_27] == 23


def test_media_dia_anterior_normal():
    # Preparar: 5 dias de março (sem mudança de hora). O dia 1/3 vale 0, o 2/3 vale 1, ...
    precos = precos_por_dia("2025-03-01", 5)
    resultado = media_dia_anterior(precos)
    meio_dia_do_dia_3 = pd.Timestamp("2025-03-04 12:00", tz=FUSO)
    assert resultado.loc[meio_dia_do_dia_3] == 2
    meio_dia_do_dia_0 = pd.Timestamp("2025-03-01 12:00", tz=FUSO)
    assert pd.isna(resultado.loc[meio_dia_do_dia_0])


def test_media_dia_anterior_mudanca_de_hora():
    precos = precos_por_dia("2025-10-24", 5)
    resultado = media_dia_anterior(precos)
    ultima_hora_do_dia_26 = pd.Timestamp("2025-10-26 22:00", tz="UTC")
    primeira_hora_do_dia_27 = pd.Timestamp("2025-10-26 23:00", tz="UTC")
    assert resultado.loc[ultima_hora_do_dia_26] == 1
    assert resultado.loc[primeira_hora_do_dia_27] == 2


def test_media_7_dias():
    precos = precos_por_dia("2025-03-01", 10)
    resultado = media_7_dias(precos)
    meio_dia_do_dia_7 = pd.Timestamp("2025-03-08 12:00", tz=FUSO)
    assert resultado.loc[meio_dia_do_dia_7] == 3


def test_media_7_dias_sem_dias_suficientes():
    precos = precos_por_dia("2025-03-01", 10)
    resultado = media_7_dias(precos)
    meio_dia_do_dia_6 = pd.Timestamp("2025-03-07 12:00", tz=FUSO)
    assert pd.isna(resultado.loc[meio_dia_do_dia_6])


def test_construir_features_uma_linha_por_hora():
    tabela = tabela_falsa("2025-03-01", 10)
    features = construir_features(tabela)
    # Verificar: uma linha por hora de PT, ou seja, 240 (e não 480, que seriam PT e ES juntos).
    assert len(features) == 10 * 24
    # Cada hora aparece uma só vez.
    assert features["time"].is_unique
    # A coluna pais desaparece: a tabela de features é só de Portugal.
    assert "pais" not in features.columns


def test_construir_features_usa_os_precos_de_pt():
    tabela = tabela_falsa("2025-03-01", 10)
    features = construir_features(tabela)
    hora = pd.Timestamp("2025-03-09 12:00", tz=FUSO)
    valor = features.loc[features["time"] == hora, "media_dia_anterior"].item()
    assert valor == 7


def test_construir_features_consumos():
    tabela = tabela_falsa("2025-03-01", 10)
    features = construir_features(tabela)
    assert (features["consumo_es"] == 500).all()
    assert (features["consumo_pt"] == 100).all()


def test_construir_features_meteorologia():
    tabela = tabela_falsa("2025-03-01", 10)
    features = construir_features(tabela)
    assert (features["vento"] == 3).all()
    assert (features["sol"] == 300).all()
    assert (features["temperatura"] == 13).all()


def test_construir_features_sem_leakage():
    # Se os preços do dia D mudarem, nenhuma feature do dia D pode mudar.
    # Se alguma mudar, é porque usa preços de D, que às 11h de D−1 ainda não se conhecem.
    tabela = tabela_falsa("2025-03-01", 10)
    ultimo_dia = pd.Timestamp("2025-03-10", tz=FUSO)

    alterada = tabela.copy()
    mudar = (alterada["pais"] == "PT") & (alterada["time"] >= ultimo_dia)
    alterada.loc[mudar, "preco"] = 9999

    antes = construir_features(tabela)
    depois = construir_features(alterada)

    antes = antes[antes["time"] >= ultimo_dia].drop(columns="preco")
    depois = depois[depois["time"] >= ultimo_dia].drop(columns="preco")
    pd.testing.assert_frame_equal(antes, depois)


def test_trocar_meteorologia_usa_a_media_dos_locais():
    trocada = trocar_meteorologia(features_com_meteo(), meteo_falsa())
    hora = pd.Timestamp("2025-03-01 13:00", tz="UTC")
    linha = trocada[trocada["time"] == hora]
    assert linha["vento"].item() == 3
    assert linha["temperatura"].item() == 13


def test_trocar_meteorologia_deixa_em_falta_as_horas_sem_meteo():
    trocada = trocar_meteorologia(features_com_meteo(), meteo_falsa())
    hora = pd.Timestamp("2025-03-01 12:00", tz="UTC")
    linha = trocada[trocada["time"] == hora]
    assert pd.isna(linha["vento"].item())


def test_trocar_meteorologia_nao_mexe_no_resto():
    features = features_com_meteo()
    trocada = trocar_meteorologia(features, meteo_falsa())
    assert trocada["preco_24h"].tolist() == [1.0, 2.0, 3.0]
    assert trocada["preco"].tolist() == [10.0, 20.0, 30.0]
    assert (features["vento"] == 99.0).all()


def test_media_dos_locais_ignora_um_local_a_mais():
    colunas = meteo_larga_falsa()
    colunas["wind_speed_100m_extra"] = 999.0  # um local que não é da v1 nem da v2
    tabela = pd.DataFrame([colunas])
    media = media_dos_locais(tabela, "wind_speed_100m", LOCAIS_V1_V2)
    assert media.iloc[0] == 3


def test_media_dos_locais_sem_um_local_da_erro():
    colunas = meteo_larga_falsa()
    del colunas["wind_speed_100m_madrid"]  # falta um dos pontos da v1 e da v2
    tabela = pd.DataFrame([colunas])
    with pytest.raises(KeyError):
        media_dos_locais(tabela, "wind_speed_100m", LOCAIS_V1_V2)
