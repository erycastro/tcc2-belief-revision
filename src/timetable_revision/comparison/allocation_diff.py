import pandas as pd

from timetable_revision.domain.allocation_changes import (
    AllocationChange,
    MeetingAllocationChange,
)


def _is_room_aware(
    dataframe: pd.DataFrame,
) -> bool:
    required_columns = {
        "meeting_index",
        "horario",
        "sala",
    }

    return required_columns.issubset(
        dataframe.columns
    )


def _normalize_course_name(
    value,
) -> str | None:
    if value is None:
        return None

    if pd.isna(value):
        return None

    name = str(value).strip()

    if not name:
        return None

    return name


def _compare_legacy_allocation_sigaa(
    original: pd.DataFrame,
    revised: pd.DataFrame,
) -> tuple[AllocationChange, ...]:
    revised_by_section = {
        (
            row.disciplina,
            row.turma,
        ): row
        for row in revised.itertuples(
            index=False
        )
    }

    changes = []

    for original_row in original.itertuples(
        index=False
    ):
        key = (
            original_row.disciplina,
            original_row.turma,
        )

        revised_row = revised_by_section.get(
            key
        )

        if revised_row is None:
            continue

        if (
            original_row.docente
            == revised_row.docente
        ):
            continue

        schedules = tuple(
            schedule.strip()
            for schedule
            in revised_row.horarios.split("|")
        )

        course_name = _normalize_course_name(
            getattr(
                original_row,
                "disciplina_nome",
                None,
            )
        )

        if course_name is None:
            course_name = (
                _normalize_course_name(
                    getattr(
                        revised_row,
                        "disciplina_nome",
                        None,
                    )
                )
            )

        changes.append(
            AllocationChange(
                course_code=(
                    original_row.disciplina
                ),
                section_code=(
                    original_row.turma
                ),
                old_professor=(
                    original_row.docente
                ),
                new_professor=(
                    revised_row.docente
                ),
                schedules=schedules,
                course_name=course_name,
            )
        )

    return tuple(changes)


def _compare_room_aware_allocations(
    original: pd.DataFrame,
    revised: pd.DataFrame,
) -> tuple[AllocationChange, ...]:
    required_columns = {
        "disciplina",
        "turma",
        "meeting_index",
        "horario",
        "docente",
        "sala",
    }

    missing_original = (
        required_columns
        - set(original.columns)
    )

    if missing_original:
        raise ValueError(
            "Colunas ausentes na solução original: "
            f"{sorted(missing_original)}"
        )

    missing_revised = (
        required_columns
        - set(revised.columns)
    )

    if missing_revised:
        raise ValueError(
            "Colunas ausentes na solução revisada: "
            f"{sorted(missing_revised)}"
        )

    occurrence_key = [
        "disciplina",
        "turma",
        "meeting_index",
    ]

    if original.duplicated(
        subset=occurrence_key
    ).any():
        raise ValueError(
            "A solução original possui "
            "ocorrências duplicadas."
        )

    if revised.duplicated(
        subset=occurrence_key
    ).any():
        raise ValueError(
            "A solução revisada possui "
            "ocorrências duplicadas."
        )

    original_keys = set(
        map(
            tuple,
            original[
                occurrence_key
            ].itertuples(
                index=False,
                name=None,
            ),
        )
    )

    revised_keys = set(
        map(
            tuple,
            revised[
                occurrence_key
            ].itertuples(
                index=False,
                name=None,
            ),
        )
    )

    if original_keys != revised_keys:
        raise ValueError(
            "As soluções original e revisada "
            "devem possuir exatamente as "
            "mesmas ocorrências."
        )

    original_columns = (
        occurrence_key
        + [
            "horario",
            "docente",
            "sala",
        ]
    )

    revised_columns = (
        occurrence_key
        + [
            "horario",
            "docente",
            "sala",
        ]
    )

    if (
        "disciplina_nome"
        in original.columns
    ):
        original_columns.append(
            "disciplina_nome"
        )

    if (
        "disciplina_nome"
        in revised.columns
    ):
        revised_columns.append(
            "disciplina_nome"
        )

    merged = original[
        original_columns
    ].merge(
        revised[
            revised_columns
        ],
        on=occurrence_key,
        how="inner",
        suffixes=(
            "_original",
            "_revisado",
        ),
        validate="one_to_one",
    )

    changes = []

    grouped = merged.groupby(
        [
            "disciplina",
            "turma",
        ],
        sort=False,
    )

    for (
        course_code,
        section_code,
    ), group in grouped:
        original_professors = (
            group["docente_original"]
            .drop_duplicates()
            .tolist()
        )

        revised_professors = (
            group["docente_revisado"]
            .drop_duplicates()
            .tolist()
        )

        if len(original_professors) != 1:
            raise ValueError(
                "A solução original possui mais "
                "de um professor para a turma "
                f"{course_code}/"
                f"{section_code}."
            )

        if len(revised_professors) != 1:
            raise ValueError(
                "A solução revisada possui mais "
                "de um professor para a turma "
                f"{course_code}/"
                f"{section_code}."
            )

        old_professor = (
            original_professors[0]
        )

        new_professor = (
            revised_professors[0]
        )

        group = group.sort_values(
            "meeting_index"
        )

        schedules = tuple(
            group[
                "horario_revisado"
            ].tolist()
        )

        meeting_changes = []

        for row in group.itertuples(
            index=False
        ):
            old_schedule = (
                row.horario_original
            )

            new_schedule = (
                row.horario_revisado
            )

            old_room = str(
                row.sala_original
            ).strip()

            new_room = str(
                row.sala_revisado
            ).strip()

            schedule_changed = (
                old_schedule
                != new_schedule
            )

            room_changed = (
                old_room
                != new_room
            )

            if (
                not schedule_changed
                and not room_changed
            ):
                continue

            meeting_changes.append(
                MeetingAllocationChange(
                    meeting_index=int(
                        row.meeting_index
                    ),
                    old_schedule=(
                        old_schedule
                    ),
                    new_schedule=(
                        new_schedule
                    ),
                    old_room=old_room,
                    new_room=new_room,
                )
            )

        professor_changed = (
            old_professor
            != new_professor
        )

        if (
            not professor_changed
            and not meeting_changes
        ):
            continue

        course_name = None

        if (
            "disciplina_nome_original"
            in group.columns
        ):
            names = (
                group[
                    "disciplina_nome_original"
                ]
                .dropna()
                .astype(str)
                .str.strip()
            )

            if not names.empty:
                course_name = (
                    names.iloc[0]
                )

        elif (
            "disciplina_nome"
            in group.columns
            and "disciplina_nome"
            in original.columns
        ):
            names = (
                group[
                    "disciplina_nome"
                ]
                .dropna()
                .astype(str)
                .str.strip()
            )

            if not names.empty:
                course_name = (
                    names.iloc[0]
                )

        if (
            course_name is None
            and "disciplina_nome_revisado"
            in group.columns
        ):
            names = (
                group[
                    "disciplina_nome_revisado"
                ]
                .dropna()
                .astype(str)
                .str.strip()
            )

            if not names.empty:
                course_name = (
                    names.iloc[0]
                )

        if (
            course_name is None
            and "disciplina_nome"
            in group.columns
            and "disciplina_nome"
            in revised.columns
        ):
            names = (
                group[
                    "disciplina_nome"
                ]
                .dropna()
                .astype(str)
                .str.strip()
            )

            if not names.empty:
                course_name = (
                    names.iloc[0]
                )

        changes.append(
            AllocationChange(
                course_code=course_code,
                section_code=section_code,
                old_professor=(
                    old_professor
                ),
                new_professor=(
                    new_professor
                ),
                schedules=schedules,
                meeting_changes=tuple(
                    meeting_changes
                ),
                course_name=course_name,
            )
        )

    return tuple(changes)


def compare_allocation_sigaa(
    original: pd.DataFrame,
    revised: pd.DataFrame,
) -> tuple[AllocationChange, ...]:
    original_room_aware = (
        _is_room_aware(original)
    )

    revised_room_aware = (
        _is_room_aware(revised)
    )

    if (
        original_room_aware
        != revised_room_aware
    ):
        raise ValueError(
            "As soluções original e revisada "
            "devem estar no mesmo formato."
        )

    if original_room_aware:
        return (
            _compare_room_aware_allocations(
                original,
                revised,
            )
        )

    return (
        _compare_legacy_allocation_sigaa(
            original,
            revised,
        )
    )