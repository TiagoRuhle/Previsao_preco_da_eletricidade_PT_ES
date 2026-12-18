from datetime import date

import pandas as pd

from src.config import PASTA_MERCADO
from src.ingest.mercado import ANO_INICIO, PAISES, periodo_mes

PRECO_MIN = -500
PRECO_MAX = 4000


def validar_mes(df: pd.DataFrame, inicio: pd.Timestamp, fim: pd.Timestamp) -> list[str]:
    """Devolve a lista de problemas encontrados no mês. Lista vazia = sem problemas."""
    problemas = []

    # 1. horas esperadas vs horas presentes
    esperadas = pd.date_range(inicio, fim, freq="h", inclusive="left").tz_convert("UTC")
    presentes = pd.DatetimeIndex(df["time"])
    em_falta = esperadas.difference(presentes)
    a_mais = presentes.difference(esperadas)
    if len(em_falta) > 0:
        problemas.append(f"{len(em_falta)} horas em falta")
    if len(a_mais) > 0:
        problemas.append(f"{len(a_mais)} horas fora do período")

    # 2. horas duplicadas
    duplicadas = df["time"].duplicated().sum()
    if duplicadas > 0:
        problemas.append(f"{duplicadas} horas duplicadas")

    # 3. valores em falta
    for coluna in ["preco", "consumo_previsto"]:
        vazios = df[coluna].isna().sum()
        if vazios > 0:
            problemas.append(f"{vazios} valores em falta em {coluna}")

    # 4. preços impossíveis
    abaixo = (df["preco"] < PRECO_MIN).sum()
    acima = (df["preco"] > PRECO_MAX).sum()
    if abaixo > 0:
        problemas.append(f"{abaixo} preços abaixo de {PRECO_MIN}")
    if acima > 0:
        problemas.append(f"{acima} preços acima de {PRECO_MAX}")

    # 5. consumo impossível
    consumo_invalido = (df["consumo_previsto"] <= 0).sum()
    if consumo_invalido > 0:
        problemas.append(f"{consumo_invalido} valores de consumo <= 0")

    return problemas


def meses_esperados(paises: list[str], ano_inicio: int, hoje: date) -> list[str]:
    """Nomes dos ficheiros que deviam existir, no formato 'PT_2026-01'."""
    nomes = []
    for pais in paises:
        for ano in range(ano_inicio, hoje.year + 1):
            for mes in range(1, 13):
                if periodo_mes(ano, mes, hoje) is not None:
                    nomes.append(f"{pais}_{ano}-{mes:02d}")
    return nomes


def ficheiros_em_falta(esperados: list[str], existentes: list[str]) -> list[str]:
    """Os esperados que não existem, por ordem."""
    existentes = set(existentes)
    return [f for f in esperados if f not in existentes]


if __name__ == "__main__":
    hoje = date.today()
    existentes = [caminho.stem for caminho in PASTA_MERCADO.glob("*.parquet")]
    em_falta = ficheiros_em_falta(meses_esperados(PAISES, ANO_INICIO, hoje), existentes)
    if em_falta:
        print(f"{len(em_falta)} ficheiros em falta: {', '.join(em_falta[:5])}...")

    for caminho in sorted(PASTA_MERCADO.glob("*.parquet")):
        pais, ano_mes = caminho.stem.split("_")
        ano, mes = (int(x) for x in ano_mes.split("-"))
        inicio, fim = periodo_mes(ano, mes, hoje)
        df = pd.read_parquet(caminho)
        problemas = validar_mes(df, inicio, fim)
        if problemas:
            print(f"{pais} {ano}-{mes:02d}: " + "; ".join(problemas))
    print("Validação terminada.")
