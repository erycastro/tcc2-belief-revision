import pandas as pd

from timetable_revision.domain.allocation_changes import (
    AllocationChange,
)


def compare_allocation_sigaa(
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
            )
        )

    return tuple(changes)