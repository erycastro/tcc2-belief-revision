from dataclasses import dataclass
from typing import TypeAlias

from timetable_revision.domain.sigaa import Meeting


@dataclass(frozen=True)
class SectionTimeUnavailable:
    course_code: str
    section_code: str
    meeting: Meeting


SigaaPerturbation: TypeAlias = SectionTimeUnavailable