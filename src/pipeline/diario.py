"""A execução diária: atualiza os dados até amanhã e prevê o dia seguinte com as duas versões."""

import subprocess
import sys
from pathlib import Path

import pandas as pd

from src.config import ALVO, CALENDARIO, FEATURES, FEATURES_PREVISTA, FUSO, PREVISOES, REAIS
from src.models.prever import DadosEmFalta, prever_dia

# Só quando o calendário ainda não existe (por exemplo, a primeira vez no GitHub):
# os feriados e o calendário são construídos até 2027, e não mudam de dia para dia.
PREPARACAO = ["src.ingest.feriados", "src.features.calendario"]

# Os passos do pipeline, pela ordem em que têm de correr.
PASSOS = [
    "src.ingest.mercado",
    "src.ingest.meteo",
    "src.ingest.meteo_prevista",
    "src.validation.mercado",
    "src.features.tabela_horario",
    "src.features.modelo",
]

# As previsões só contam se forem feitas antes das 11h de Madrid (a definição do problema).
HORA_LIMITE = 11


def correr(modulo: str) -> None:
    """Corre um passo do pipeline. Se falhar, pára tudo (check=True)."""
    print(f"=== {modulo}", flush=True)
    subprocess.run([sys.executable, "-m", modulo], check=True)


def dia_a_prever(agora: pd.Timestamp) -> pd.Timestamp:
    """O dia seguinte ao de `agora`, em Madrid, à meia-noite. O `agora` pode vir em qualquer fuso
    (o GitHub Actions corre em UTC): o que conta é a data em Madrid."""
    return agora.tz_convert(FUSO).normalize() + pd.DateOffset(days=1)


def guardar_previsoes(novas: pd.DataFrame, caminho: Path) -> int:
    """Acrescenta as previsões novas ao ficheiro, sem nunca reescrever as que já lá estão:
    se uma hora e versão já existir, fica a previsão antiga (a feita mais cedo).
    Devolve o número de linhas acrescentadas."""
    if caminho.exists():
        antigas = pd.read_csv(caminho)
        antigas["feita_em"] = pd.to_datetime(antigas["feita_em"], utc=True)
        antigas["time"] = pd.to_datetime(antigas["time"], utc=True)
    else:
        antigas = pd.DataFrame(columns=novas.columns)

    juntas = pd.concat([antigas, novas], ignore_index=True)
    juntas = juntas.drop_duplicates(subset=["time", "versao"], keep="first")
    acrescentadas = len(juntas) - len(antigas)

    caminho.parent.mkdir(parents=True, exist_ok=True)
    juntas.to_csv(caminho, index=False)
    return acrescentadas


def pode_guardar(agora: pd.Timestamp) -> bool:
    """True se `agora` for antes da HORA_LIMITE, em Madrid."""
    return agora.tz_convert(FUSO).hour < HORA_LIMITE


def ja_previsto(caminho: Path, dia: pd.Timestamp) -> bool:
    """True se o ficheiro das previsões já tiver alguma previsão para `dia` (em Madrid)."""
    if not caminho.exists():
        return False
    horas = pd.to_datetime(pd.read_csv(caminho, usecols=["time"])["time"], utc=True)
    fim = dia + pd.DateOffset(days=1)
    return bool(((horas >= dia) & (horas < fim)).any())


def guardar_reais(features: pd.DataFrame, previsoes: Path, caminho: Path) -> int:
    """Acrescenta ao ficheiro os preços reais das horas já previstas que ainda lá não estão.
    Devolve o número de horas acrescentadas."""
    # as horas foram previstas? (se ainda não há previsões, não há nada a fazer)
    if not previsoes.exists():
        return 0
    previstas = pd.to_datetime(pd.read_csv(previsoes, usecols=["time"])["time"], utc=True)

    # os preços reais já estão guardados?
    if caminho.exists():
        antigas = pd.read_csv(caminho)
        antigas["time"] = pd.to_datetime(antigas["time"], utc=True)
    else:
        antigas = pd.DataFrame(columns=["time", ALVO])

    mascara = (
        features["time"].isin(previstas)  # a hora foi prevista
        & ~features["time"].isin(antigas["time"])  # e ainda não foi guardada
        & features[ALVO].notna()  # e o preço já saiu
    )
    novas = features.loc[mascara, ["time", ALVO]]

    # Juntar os novos aos antigos, e escrever o ficheiro
    juntas = pd.concat([antigas, novas], ignore_index=True)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    juntas.to_csv(caminho, index=False)
    return len(novas)


if __name__ == "__main__":
    dia = dia_a_prever(pd.Timestamp.now(tz="UTC"))
    if ja_previsto(PREVISOES, dia):
        print(f"Já há previsões para {dia.date()}: nada a fazer.")
        sys.exit(0)
    if not CALENDARIO.exists():
        for modulo in PREPARACAO:
            correr(modulo)
    for modulo in PASSOS:
        correr(modulo)

    features = pd.read_parquet(FEATURES)
    acrescentadas = guardar_reais(features, PREVISOES, REAIS)
    print(f"{acrescentadas} preços reais novos guardados em {REAIS}")
    try:
        previsoes = prever_dia(features, pd.read_parquet(FEATURES_PREVISTA), dia)
    except DadosEmFalta as erro:
        print(f"{erro} Fica para a próxima tentativa.")
        sys.exit(0)
    print(f"\nPrevisões para {dia.date()}:")
    print(previsoes.pivot(index="time", columns="versao", values="previsto").round(1))

    agora = pd.Timestamp.now(tz="UTC")
    if not pode_guardar(agora):
        print(f"Depois das {HORA_LIMITE}h de Madrid: as previsões não são guardadas.")
    else:
        previsoes["feita_em"] = agora
        previsoes["previsto"] = previsoes["previsto"].round(2)
        acrescentadas = guardar_previsoes(
            previsoes[["feita_em", "time", "versao", "previsto"]], PREVISOES
        )
        print(f"{acrescentadas} previsões novas guardadas em {PREVISOES}")
