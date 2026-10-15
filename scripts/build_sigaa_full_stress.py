from pathlib import Path

import pandas as pd


SOURCE = Path(
    "data/raw/turmas_sigaa_2026_2.csv"
)

TARGET = Path(
    "data/sigaa_full"
)

TARGET.mkdir(
    parents=True,
    exist_ok=True,
)


sigaa = pd.read_csv(
    SOURCE,
    sep=";",
)


# --------------------------------------------------
# TURMAS
# --------------------------------------------------

sigaa.to_csv(
    TARGET / "turmas.csv",
    sep=";",
    index=False,
)


# --------------------------------------------------
# PREFERÊNCIAS / ELEGIBILIDADE PROVISÓRIA
#
# Regra:
# todo professor observado ministrando uma disciplina
# é considerado elegível para qualquer turma dela.
#
# NÃO representa a lista oficial de preferências.
# --------------------------------------------------

preferences = (
    sigaa[
        [
            "docente",
            "disciplina",
        ]
    ]
    .drop_duplicates()
    .copy()
)

preferences[
    "prioridade"
] = 1


# --------------------------------------------------
# EXCEÇÃO TEMPORÁRIA
#
# QXD0163 possui duas turmas com Diana no mesmo
# horário SEG 10:00-12:00.
#
# O modelo atual interpreta isso como conflito,
# pois ainda não representa ofertas compartilhadas.
#
# Este professor é puramente sintético e existe
# somente para permitir o stress test.
# --------------------------------------------------

temporary_candidate = pd.DataFrame(
    [
        {
            "docente": (
                "PROFESSOR TESTE QXD0163"
            ),
            "disciplina": "QXD0163",
            "prioridade": 1,
        }
    ]
)

preferences = pd.concat(
    [
        preferences,
        temporary_candidate,
    ],
    ignore_index=True,
)

preferences = (
    preferences.drop_duplicates(
        subset=[
            "docente",
            "disciplina",
        ]
    )
)

preferences.to_csv(
    TARGET / "preferencias.csv",
    sep=";",
    index=False,
)


# --------------------------------------------------
# PERTURBAÇÃO
#
# Mantemos o cenário que já conhecemos:
# David indisponível SEG 10:00-12:00.
#
# QXD0007 possui vários professores observados,
# então existe espaço para realocação.
# --------------------------------------------------

perturbations = pd.DataFrame(
    [
        {
            "tipo": (
                "professor_indisponivel"
            ),
            "docente": (
                "DAVID SENA OLIVEIRA"
            ),
            "dia": "SEG",
            "inicio": "10:00",
            "fim": "12:00",
        }
    ]
)

perturbations.to_csv(
    TARGET
    / "perturbacoes_alocacao.csv",
    sep=";",
    index=False,
)


print(
    f"Turmas: {len(sigaa)}"
)

print(
    "Disciplinas:",
    sigaa["disciplina"].nunique(),
)

print(
    "Docentes:",
    sigaa["docente"].nunique(),
)

print(
    "Preferências experimentais:",
    len(preferences),
)

print(
    f"Instância criada em: {TARGET}"
)