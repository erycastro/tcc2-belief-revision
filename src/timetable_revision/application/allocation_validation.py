import pandas as pd


class AllocationInputError(ValueError):
    """Erro semântico nos dados de entrada da alocação."""


def validate_allocation_inputs(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
) -> None:
    """
    Valida invariantes que envolvem conjuntamente
    a alocação atual e a tabela de preferências.
    """

    _validate_unique_sections(sigaa)
    _validate_unique_preferences(preferences)
    _validate_course_coverage(sigaa, preferences)
    _validate_current_professors(sigaa, preferences)


def _validate_unique_sections(
    sigaa: pd.DataFrame,
) -> None:
    duplicates = sigaa[
        sigaa.duplicated(
            subset=[
                "disciplina",
                "turma",
            ],
            keep=False,
        )
    ]

    if duplicates.empty:
        return

    sections = (
        duplicates[
            [
                "disciplina",
                "turma",
            ]
        ]
        .drop_duplicates()
    )

    descriptions = [
        f"{row.disciplina}/{row.turma}"
        for row in sections.itertuples(
            index=False
        )
    ]

    raise AllocationInputError(
        "Há turmas duplicadas no SIGAA: "
        + ", ".join(descriptions)
    )


def _validate_unique_preferences(
    preferences: pd.DataFrame,
) -> None:
    duplicates = preferences[
        preferences.duplicated(
            subset=[
                "docente",
                "disciplina",
            ],
            keep=False,
        )
    ]

    if duplicates.empty:
        return

    pairs = (
        duplicates[
            [
                "docente",
                "disciplina",
            ]
        ]
        .drop_duplicates()
    )

    descriptions = [
        (
            f"{row.docente} -> "
            f"{row.disciplina}"
        )
        for row in pairs.itertuples(
            index=False
        )
    ]

    raise AllocationInputError(
        "Há preferências duplicadas: "
        + ", ".join(descriptions)
    )


def _validate_course_coverage(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
) -> None:
    sigaa_courses = set(
        sigaa["disciplina"]
    )

    preference_courses = set(
        preferences["disciplina"]
    )

    missing = sorted(
        sigaa_courses
        - preference_courses
    )

    if not missing:
        return

    raise AllocationInputError(
        "Há disciplinas sem nenhum "
        "docente candidato: "
        + ", ".join(missing)
    )


def _validate_current_professors(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
) -> None:
    current = (
        sigaa[
            [
                "disciplina",
                "docente",
            ]
        ]
        .drop_duplicates()
    )

    eligible = (
        preferences[
            [
                "disciplina",
                "docente",
            ]
        ]
        .drop_duplicates()
    )

    comparison = current.merge(
        eligible,
        on=[
            "disciplina",
            "docente",
        ],
        how="left",
        indicator=True,
    )

    invalid = comparison[
        comparison["_merge"]
        == "left_only"
    ]

    if invalid.empty:
        return

    descriptions = [
        (
            f"{row.docente} "
            f"em {row.disciplina}"
        )
        for row in invalid.itertuples(
            index=False
        )
    ]

    raise AllocationInputError(
        "A alocação atual contém docentes "
        "que não aparecem como candidatos "
        "para a disciplina: "
        + ", ".join(descriptions)
    )
