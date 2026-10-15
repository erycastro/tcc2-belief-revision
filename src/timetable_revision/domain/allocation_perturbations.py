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