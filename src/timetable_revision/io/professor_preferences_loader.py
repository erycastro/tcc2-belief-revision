from pathlib import Path

import pandas as pd


PREFERENCE_COLUMNS = [
    "docente",
    "disciplina",
    "prioridade",
]


def load_professor_preferences(
    path: str | Path,
) -> pd.DataFrame:
    dataframe = pd.read_csv(
        path,
        sep=";",
        encoding="utf-8-sig",
    )

    missing_columns = [
        column
        for column in PREFERENCE_COLUMNS
        if column not in dataframe.columns
    ]

    if missing_columns:
        raise ValueError(
            "Colunas ausentes na tabela de preferências: "
            + ", ".join(missing_columns)
        )

    dataframe = dataframe[
        PREFERENCE_COLUMNS
    ].copy()

    dataframe["docente"] = (
        dataframe["docente"]
        .astype(str)
        .str.strip()
    )

    dataframe["disciplina"] = (
        dataframe["disciplina"]
        .astype(str)
        .str.strip()
    )

    dataframe["prioridade"] = (
        dataframe["prioridade"]
        .astype(int)
    )

    return dataframe