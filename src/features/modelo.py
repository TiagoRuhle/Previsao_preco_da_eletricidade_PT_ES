import pandas as pd

from src.config import FEATURES, FEATURES_PREVISTA, FUSO, PASTA_METEO_PREVISTA, TABELA_HORARIA
from src.features.tabela_horario import alinhar_com_o_mercado, ler_pasta, meteo_largo
from src.models.baselines import deslocar

CALENDARIO = ["hora_es", "dia_semana_es", "mes", "feriado_pt", "feriado_es"]
DESFASAMENTOS = [24, 48, 168]
METEOROLOGIA = {
    "vento": "wind_speed_100m",
    "sol": "shortwave_radiation",
    "temperatura": "temperature_2m",
}
# Os pontos da meteorologia da v1 e da v2: fazem parte da definição destas versões, e não mudam.
# Um local acrescentado ao config/locais.csv não entra aqui: mudaria os dois modelos a meio do
# teste em tempo real. É a única lista de locais no código, e é de propósito.
LOCAIS_V1_V2 = ["lisboa", "porto", "beja", "viseu", "madrid", "sevilha", "saragoca"]


def preco_passado(precos: pd.Series, horas: int) -> pd.Series:
    """O preço de há `horas` horas, mas só se for de um dia (de Madrid) anterior ao da hora
    prevista. Caso contrário, fica em falta: o preço desse dia ainda não seria conhecido."""
    deslocado = deslocar(precos, horas)
    dia_previsto = dia_de_madrid(precos.index)
    dia_origem = dia_de_madrid(precos.index - pd.Timedelta(hours=horas))
    return deslocado.where(dia_origem < dia_previsto)


def dia_de_madrid(indice: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """O dia (sem fuso horário) de Madrid correspondente a cada hora do índice."""
    return indice.tz_convert(FUSO).normalize().tz_localize(None)


def valor_do_dia_anterior(por_dia, indice: pd.DatetimeIndex) -> pd.Series:
    """Para cada hora do `indice`, o valor do dia (de Madrid) anterior, se houver."""
    dia_anterior = dia_de_madrid(indice) - pd.Timedelta(days=1)
    valores = por_dia.reindex(dia_anterior).to_numpy()
    return pd.Series(valores, index=indice)


def medias_diarias(precos: pd.Series) -> pd.Series:
    """A média dos preços de cada dia de Madrid. O índice é o dia, sem fuso horário."""
    dias = dia_de_madrid(precos.index)
    return precos.groupby(dias).mean()


def media_dia_anterior(precos: pd.Series) -> pd.Series:
    """Para cada hora, a média dos preços do dia (de Madrid) anterior."""
    medias = medias_diarias(precos)
    return valor_do_dia_anterior(medias, precos.index)


def media_7_dias(precos: pd.Series) -> pd.Series:
    """Para cada hora do dia D, a média dos preços dos 7 dias de D−7 a D−1."""
    medias = medias_diarias(precos).rolling("7D", min_periods=7).mean()
    return valor_do_dia_anterior(medias, precos.index)


def media_dos_locais(tabela: pd.DataFrame, variavel: str, locais: list[str]) -> pd.Series:
    """A média de uma variável meteorológica nos locais, para cada hora."""
    colunas = [f"{variavel}_{local}" for local in locais]
    return tabela[colunas].mean(axis=1)


def construir_features(tabela: pd.DataFrame) -> pd.DataFrame:
    """A tabela de features do modelo: uma linha por hora de Portugal, com o preço como alvo."""
    pt = tabela[tabela["pais"] == "PT"].set_index("time").sort_index()
    es = tabela[tabela["pais"] == "ES"].set_index("time").sort_index()
    precos = pt["preco"]

    features = pt[CALENDARIO].copy()
    for horas in DESFASAMENTOS:
        features[f"preco_{horas}h"] = preco_passado(precos, horas)
    features["media_dia_anterior"] = media_dia_anterior(precos)
    features["media_7_dias"] = media_7_dias(precos)
    features["consumo_pt"] = pt["consumo_previsto"]
    features["consumo_es"] = es["consumo_previsto"].reindex(pt.index)
    for nome, variavel in METEOROLOGIA.items():
        features[nome] = media_dos_locais(pt, variavel, locais=LOCAIS_V1_V2)
    features["preco"] = precos
    return features.reset_index()


def meteorologia_por_hora(meteo: pd.DataFrame) -> pd.DataFrame:
    """As features de meteorologia (a média dos pontos da v1 e da v2 de cada variável) para cada
    hora, já alinhadas com as horas do mercado. Serve para a meteorologia real e para a prevista.
    O índice é a hora (time)."""
    largo = meteo_largo(alinhar_com_o_mercado(meteo)).set_index("time")
    return pd.DataFrame(
        {
            nome: media_dos_locais(largo, variavel, locais=LOCAIS_V1_V2)
            for nome, variavel in METEOROLOGIA.items()
        }
    )


def trocar_meteorologia(features: pd.DataFrame, meteo: pd.DataFrame) -> pd.DataFrame:
    """A mesma tabela de features, com as colunas da meteorologia calculadas a partir de outra
    meteorologia (por exemplo, a prevista). As horas sem essa meteorologia ficam em falta."""
    por_hora = meteorologia_por_hora(meteo).reindex(features["time"])
    trocada = features.copy()
    for nome in METEOROLOGIA:
        trocada[nome] = por_hora[nome].to_numpy()
    return trocada


if __name__ == "__main__":
    tabela = pd.read_parquet(TABELA_HORARIA)
    features = construir_features(tabela)
    features.to_parquet(FEATURES, index=False)
    print(features.shape)
    print(features.isna().sum())
    meteo_prevista = ler_pasta(PASTA_METEO_PREVISTA)
    com_prevista = trocar_meteorologia(features, meteo_prevista)
    com_prevista.to_parquet(FEATURES_PREVISTA, index=False)
    print("Com a meteorologia prevista:")
    print(com_prevista[list(METEOROLOGIA)].isna().sum())
