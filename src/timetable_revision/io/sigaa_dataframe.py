from pathlib import Path

import pandas as pd

from timetable_revision.domain.time_slots import (
    EXPERIMENTAL_TIME_SLOTS,
    meeting_to_string,
)


SIGAA_COLUMNS = [
    "disciplina",
    "turma",
    "docente",
    "horarios",
    "matriculados",
    "capacidade",
]

OPTIONAL_SIGAA_COLUMNS = [
    "disciplina_nome",
]


def _include_course_name(
    dataframe: pd.DataFrame,
    columns: list[str],
) -> list[str]:
    result = list(columns)

    if "disciplina_nome" in dataframe.columns:
        disciplina_index = result.index(
            "disciplina"
        )

        result.insert(
            disciplina_index + 1,
            "disciplina_nome",
        )

    return result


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

    selected_columns = (
        _include_course_name(
            dataframe,
            SIGAA_COLUMNS,
        )
    )

    dataframe = dataframe[
        selected_columns
    ].copy()

    text_columns = [
        "disciplina",
        "turma",
        "docente",
        "horarios",
    ]

    if (
        "disciplina_nome"
        in dataframe.columns
    ):
        text_columns.append(
            "disciplina_nome"
        )

    for column in text_columns:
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

    columns = [
        "disciplina",
        "turma",
        "horario",
        "docente_atual",
        "matriculados",
        "capacidade",
    ]

    columns = _include_course_name(
        allocations,
        columns,
    )

    return allocations[
        columns
    ]


def build_allocation_candidates(
    allocations: pd.DataFrame,
    preferences: pd.DataFrame,
) -> pd.DataFrame:
    candidate_preferences = (
        preferences.rename(
            columns={
                "docente":
                    "docente_candidato",
            }
        )
    )

    candidate_preferences = (
        candidate_preferences[
            [
                "disciplina",
                "docente_candidato",
                "prioridade",
            ]
        ]
        .drop_duplicates()
    )

    candidates = allocations.merge(
        candidate_preferences,
        on="disciplina",
        how="inner",
    )

    columns = [
        "disciplina",
        "turma",
        "horario",
        "docente_atual",
        "docente_candidato",
        "prioridade",
        "matriculados",
        "capacidade",
    ]

    columns = _include_course_name(
        candidates,
        columns,
    )

    return candidates[
        columns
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

    aggregations = {
        "docente": (
            "docente",
            get_single_professor,
        ),
        "horarios": (
            "horario",
            lambda values: "|".join(
                values
            ),
        ),
        "matriculados": (
            "matriculados",
            "first",
        ),
        "capacidade": (
            "capacidade",
            "first",
        ),
    }

    if (
        "disciplina_nome"
        in allocations.columns
    ):
        aggregations[
            "disciplina_nome"
        ] = (
            "disciplina_nome",
            "first",
        )

    sigaa = (
        allocations.groupby(
            [
                "disciplina",
                "turma",
            ],
            sort=False,
            as_index=False,
        )
        .agg(**aggregations)
    )

    columns = [
        "disciplina",
        "turma",
        "docente",
        "horarios",
        "matriculados",
        "capacidade",
    ]

    columns = _include_course_name(
        sigaa,
        columns,
    )

    return sigaa[
        columns
    ]


def add_meeting_indices(
    allocations: pd.DataFrame,
) -> pd.DataFrame:
    indexed = allocations.copy()

    indexed["meeting_index"] = (
        indexed.groupby(
            [
                "disciplina",
                "turma",
            ],
            sort=False,
        )
        .cumcount()
    )

    return indexed


def build_professor_decision_candidates(
    allocations: pd.DataFrame,
    preferences: pd.DataFrame,
) -> pd.DataFrame:
    section_columns = [
        "disciplina",
        "turma",
        "docente_atual",
        "matriculados",
        "capacidade",
    ]

    section_columns = (
        _include_course_name(
            allocations,
            section_columns,
        )
    )

    sections = (
        allocations[
            section_columns
        ]
        .drop_duplicates()
    )

    candidate_preferences = (
        preferences.rename(
            columns={
                "docente": (
                    "docente_candidato"
                ),
            }
        )
    )

    candidate_preferences = (
        candidate_preferences[
            [
                "disciplina",
                "docente_candidato",
                "prioridade",
            ]
        ]
        .drop_duplicates()
    )

    candidates = sections.merge(
        candidate_preferences,
        on="disciplina",
        how="inner",
    )

    columns = [
        "disciplina",
        "turma",
        "docente_atual",
        "docente_candidato",
        "prioridade",
        "matriculados",
        "capacidade",
    ]

    columns = _include_course_name(
        candidates,
        columns,
    )

    return candidates[
        columns
    ]


def build_time_decision_candidates(
    allocations: pd.DataFrame,
) -> pd.DataFrame:
    indexed = add_meeting_indices(
        allocations
    )

    rows = []

    for allocation in indexed.itertuples(
        index=False
    ):
        for meeting in (
            EXPERIMENTAL_TIME_SLOTS
        ):
            row = {
                "disciplina": (
                    allocation.disciplina
                ),
                "turma": (
                    allocation.turma
                ),
                "meeting_index": (
                    allocation.meeting_index
                ),
                "horario_atual": (
                    allocation.horario
                ),
                "horario_candidato": (
                    meeting_to_string(
                        meeting
                    )
                ),
                "matriculados": (
                    allocation.matriculados
                ),
                "capacidade": (
                    allocation.capacidade
                ),
            }

            if hasattr(
                allocation,
                "disciplina_nome",
            ):
                row[
                    "disciplina_nome"
                ] = allocation.disciplina_nome

            rows.append(row)

    dataframe = pd.DataFrame(rows)

    columns = [
        "disciplina",
        "turma",
        "meeting_index",
        "horario_atual",
        "horario_candidato",
        "matriculados",
        "capacidade",
    ]

    columns = _include_course_name(
        dataframe,
        columns,
    )

    return dataframe[
        columns
    ]


def build_room_decision_candidates(
    allocations: pd.DataFrame,
    rooms: pd.DataFrame,
) -> pd.DataFrame:
    required_allocation_columns = {
        "disciplina",
        "turma",
    }

    missing = (
        required_allocation_columns
        - set(allocations.columns)
    )

    if missing:
        raise ValueError(
            "Colunas ausentes em allocations: "
            f"{sorted(missing)}"
        )

    if "sala" not in rooms.columns:
        raise ValueError(
            "Coluna 'sala' ausente em rooms."
        )

    indexed_allocations = add_meeting_indices(
        allocations
    )

    meeting_columns = [
        "disciplina",
        "turma",
        "meeting_index",
    ]

    meeting_columns = _include_course_name(
        indexed_allocations,
        meeting_columns,
    )

    meetings = (
        indexed_allocations[
            meeting_columns
        ]
        .drop_duplicates()
        .reset_index(drop=True)
    )

    room_domain = rooms.copy()

    room_domain["sala"] = (
        room_domain["sala"]
        .astype(str)
        .str.strip()
    )

    room_domain = (
        room_domain[
            room_domain["sala"] != ""
        ]
        .drop_duplicates(
            subset=["sala"]
        )
        .reset_index(drop=True)
    )

    if room_domain.empty:
        raise ValueError(
            "Nenhuma sala disponível."
        )

    if "capacidade" in room_domain.columns:
        room_domain = room_domain.rename(
            columns={
                "capacidade":
                    "sala_capacidade"
            }
        )

    return (
        meetings.merge(
            room_domain,
            how="cross",
        )
        .sort_values(
            [
                "disciplina",
                "turma",
                "meeting_index",
                "sala",
            ]
        )
        .reset_index(drop=True)
    )