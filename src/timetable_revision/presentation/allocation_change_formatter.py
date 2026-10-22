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
        if change.course_name:
            heading = (
                f"{change.course_code} "
                f"- {change.course_name} "
                f"- Turma {change.section_code}"
            )
        else:
            heading = (
                f"{change.course_code} "
                f"- Turma {change.section_code}"
            )

        lines.append(
            heading
        )

        professor_changed = (
            change.old_professor
            != change.new_professor
        )

        if professor_changed:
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
                ]
            )

        if change.meeting_changes:
            lines.extend(
                [
                    "",
                    "Alterações por encontro:",
                ]
            )

            for meeting_change in (
                change.meeting_changes
            ):
                lines.append(
                    (
                        "  Encontro "
                        f"{meeting_change.meeting_index}:"
                    )
                )

                if (
                    meeting_change.old_schedule
                    != meeting_change.new_schedule
                ):
                    lines.append(
                        (
                            "    Horário: "
                            f"{meeting_change.old_schedule}"
                            " -> "
                            f"{meeting_change.new_schedule}"
                        )
                    )

                if (
                    meeting_change.old_room
                    != meeting_change.new_room
                ):
                    lines.append(
                        (
                            "    Sala: "
                            f"{meeting_change.old_room}"
                            " -> "
                            f"{meeting_change.new_room}"
                        )
                    )

        elif professor_changed:
            lines.extend(
                [
                    "",
                    "Horários:",
                ]
            )

            for schedule in (
                change.schedules
            ):
                lines.append(
                    f"  {schedule}"
                )

        lines.append("")

    return "\n".join(
        lines
    ).rstrip()