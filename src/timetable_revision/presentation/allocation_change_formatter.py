from timetable_revision.domain.allocation_changes import (
    AllocationChange,
)


def format_allocation_changes(
    changes: tuple[AllocationChange, ...],
) -> str:
    if not changes:
        return "Nenhuma alteração foi necessária."

    lines = [
        f"Alterações realizadas: {len(changes)}",
        "",
    ]

    for change in changes:
        lines.extend(
            [
                (
                    f"{change.course_code} "
                    f"- Turma {change.section_code}"
                ),
                "Horários:",
            ]
        )

        for schedule in change.schedules:
            lines.append(
                f"  {schedule}"
            )

        lines.extend(
            [
                "",
                (
                    "Docente anterior: "
                    f"{change.old_professor}"
                ),
                (
                    "Novo docente: "
                    f"{change.new_professor}"
                ),
                "",
            ]
        )

    return "\n".join(lines).rstrip()