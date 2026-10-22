from dataclasses import dataclass
from typing import TypeAlias

from timetable_revision.domain.sigaa import Meeting


@dataclass(frozen=True)
class ProfessorUnavailable:
    professor: str
    meeting: Meeting


AllocationPerturbation: TypeAlias = (
    ProfessorUnavailable
)


@dataclass(frozen=True)
class InvalidTime:
    course_code: str
    section_code: str
    meeting: Meeting


@dataclass(frozen=True)
class InvalidRoom:
    course_code: str
    section_code: str
    room: str


AllocationDecisionPerturbation: TypeAlias = (
    ProfessorUnavailable
    | InvalidTime
    | InvalidRoom
)