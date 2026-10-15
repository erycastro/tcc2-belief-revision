from timetable_revision.domain.sigaa import SigaaInput
from timetable_revision.domain.sigaa_changes import (
    SigaaSectionChange,
)


def format_sigaa_changes(
    changes: tuple[SigaaSectionChange, ...],
    original_input: SigaaInput,
) -> str:
    if not changes:
        return "Nenhuma alteração foi necessária."

    sections_by_key = {
        (
            section.course_code,
            section.section_code,
        ): section
        for section in original_input.sections
    }

    lines = [
        f"Alterações realizadas: {len(changes)}",
        "",
    ]

    for change in changes:
        key = (
            change.course_code,
            change.section_code,
        )

        section = sections_by_key[key]

        lines.extend(
            [
                (
                    f"{change.course_code} "
                    f"- Turma {change.section_code}"
                ),
                f"Docente: {section.professor}",
                "",
                "Antes:",
            ]
        )

        for meeting in change.old_meetings:
            lines.append(
                (
                    f"  {meeting.day} "
                    f"{meeting.start_time}-"
                    f"{meeting.end_time}"
                )
            )

        lines.extend(
            [
                "",
                "Depois:",
            ]
        )

        for meeting in change.new_meetings:
            lines.append(
                (
                    f"  {meeting.day} "
                    f"{meeting.start_time}-"
                    f"{meeting.end_time}"
                )
            )

        lines.append("")

    return "\n".join(lines).rstrip()