from dataclasses import dataclass

from timetable_revision.domain.instance import TimetableInstance
from timetable_revision.domain.perturbations import Perturbation
from timetable_revision.domain.solution import TimetableSolution


@dataclass(frozen=True)
class RevisionScenario:
    instance: TimetableInstance
    original_solution: TimetableSolution
    perturbations: tuple[Perturbation, ...]