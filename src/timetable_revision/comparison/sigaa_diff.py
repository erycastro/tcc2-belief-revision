from timetable_revision.domain.sigaa import (
    SigaaInput,
)
from timetable_revision.domain.sigaa_changes import (
    SigaaSectionChange,
)


def compare_sigaa_inputs(
    original: SigaaInput,
    revised: SigaaInput,
) -> tuple[SigaaSectionChange, ...]:
    revised_by_section = {
        (
            section.course_code,
            section.section_code,
        ): section
        for section in revised.sections
    }

    changes = []

    for original_section in original.sections:
        key = (
            original_section.course_code,
            original_section.section_code,
        )

        revised_section = revised_by_section.get(key)

        if revised_section is None:
            continue

        old_meetings = set(
            original_section.meetings
        )

        new_meetings = set(
            revised_section.meetings
        )

        if old_meetings == new_meetings:
            continue

        changes.append(
            SigaaSectionChange(
                course_code=original_section.course_code,
                section_code=original_section.section_code,
                old_meetings=original_section.meetings,
                new_meetings=revised_section.meetings,
            )
        )

    return tuple(changes)