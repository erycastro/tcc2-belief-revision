from dataclasses import dataclass

from timetable_revision.domain.sigaa import Meeting


@dataclass(frozen=True)
class SigaaSectionChange:
    course_code: str
    section_code: str

    old_meetings: tuple[Meeting, ...]
    new_meetings: tuple[Meeting, ...]