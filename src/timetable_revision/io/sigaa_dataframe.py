from pathlib import Path

import pandas as pd


SIGAA_COLUMNS = [
    "disciplina",
    "turma",
    "docente",
    "horarios",
    "matriculados",
    "capacidade",
]


def load_sigaa_dataframe(
    path: str | Path,
) -> pd.DataFrame:
    dataframe = pd.read_csv(
        path,
        sep=";",
        encoding="utf-8-sig",
    )

    missing_columns = [
        column
        for column in SIGAA_COLUMNS
        if column not in dataframe.columns
    ]

    if missing_columns:
        raise ValueError(
            "Colunas ausentes na entrada SIGAA: "
            + ", ".join(missing_columns)
        )

    dataframe = dataframe[
        SIGAA_COLUMNS
    ].copy()

    for column in [
        "disciplina",
        "turma",
        "docente",
        "horarios",
    ]:
        dataframe[column] = (
            dataframe[column]
            .astype(str)
            .str.strip()
        )

    dataframe["matriculados"] = (
        dataframe["matriculados"].astype(int)
    )

    dataframe["capacidade"] = (
        dataframe["capacidade"].astype(int)
    )

    return dataframe


def explode_sigaa_allocations(
    dataframe: pd.DataFrame,
) -> pd.DataFrame:
    allocations = dataframe.copy()

    allocations["horario"] = (
        allocations["horarios"]
        .str.split("|")
    )

    allocations = allocations.explode(
        "horario",
        ignore_index=True,
    )

    allocations["horario"] = (
        allocations["horario"]
        .astype(str)
        .str.strip()
    )

    allocations = allocations.rename(
        columns={
            "docente": "docente_atual",
        }
    )

    return allocations[
        [
            "disciplina",
            "turma",
            "horario",
            "docente_atual",
            "matriculados",
            "capacidade",
        ]
    ]


def build_allocation_candidates(
    allocations: pd.DataFrame,
    preferences: pd.DataFrame,
) -> pd.DataFrame:
    candidate_preferences = preferences.rename(
        columns={
            "docente": "docente_candidato",
        }
    )

    candidates = allocations.merge(
        candidate_preferences,
        on="disciplina",
        how="inner",
    )

    return candidates[
        [
            "disciplina",
            "turma",
            "horario",
            "docente_atual",
            "docente_candidato",
            "prioridade",
            "matriculados",
            "capacidade",
        ]
    ]

def collapse_allocations_to_sigaa(
    allocations: pd.DataFrame,
) -> pd.DataFrame:
    def get_single_professor(
        values: pd.Series,
    ) -> str:
        professors = (
            values
            .drop_duplicates()
            .tolist()
        )

        if len(professors) != 1:
            raise ValueError(
                "Uma turma possui mais de "
                "um docente após a revisão."
            )

        return professors[0]

    sigaa = (
        allocations.groupby(
            [
                "disciplina",
                "turma",
            ],
            sort=False,
            as_index=False,
        )
        .agg(
            docente=(
                "docente",
                get_single_professor,
            ),
            horarios=(
                "horario",
                lambda values: "|".join(
                    values
                ),
            ),
            matriculados=(
                "matriculados",
                "first",
            ),
            capacidade=(
                "capacidade",
                "first",
            ),
        )
    )

    return sigaa[
        [
            "disciplina",
            "turma",
            "docente",
            "horarios",
            "matriculados",
            "capacidade",
        ]
    ]