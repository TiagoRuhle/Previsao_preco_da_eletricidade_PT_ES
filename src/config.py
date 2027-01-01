"""As constantes partilhadas por vários módulos: o fuso do mercado, o alvo e os caminhos dos dados.
As decisões de um só módulo (os parâmetros de um modelo, as datas da divisão) ficam nesse módulo."""

from pathlib import Path

FUSO = "Europe/Madrid"
ALVO = "preco"

RAIZ = Path(__file__).resolve().parents[1]
DADOS_BRUTOS = RAIZ / "data" / "raw"
DADOS_PROCESSADOS = RAIZ / "data" / "processed"
PREVISOES = RAIZ / "previsoes" / "previsoes.csv"
REAIS = RAIZ / "previsoes" / "reais.csv"
PAGINA = RAIZ / "site" / "index.html"
LOCAIS_CSV = RAIZ / "config" / "locais.csv"
PASTA_GEM = Path("../data/raw/gem")


PASTA_METEO = DADOS_BRUTOS / "meteo"
PASTA_MERCADO = DADOS_BRUTOS / "entsoe"
FERIADOS = DADOS_BRUTOS / "feriados.parquet"
CALENDARIO = DADOS_PROCESSADOS / "calendario.parquet"
TABELA_HORARIA = DADOS_PROCESSADOS / "tabela_horaria.parquet"
FEATURES = DADOS_PROCESSADOS / "features.parquet"
PASTA_METEO_PREVISTA = DADOS_BRUTOS / "meteo_prevista"
FEATURES_PREVISTA = DADOS_PROCESSADOS / "features_prevista.parquet"
GEM_SOLAR = PASTA_GEM / "Global-Solar-Power-Tracker-February-2026.xlsx"
GEM_WIND = PASTA_GEM / "Global-Wind-Power-Tracker-February-2026.xlsx"
