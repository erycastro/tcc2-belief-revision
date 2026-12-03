from dataclasses import dataclass

from tests.support.synthetic_timetable.domain.models import Assignment
from tests.support.synthetic_timetable.domain.solution import TimetableSolution


@dataclass(frozen=True)
class Belief:
    """Uma crença que representa a preservação de uma alocação original."""

    id: str
    assignment: Assignment
    weight: int = 1


@dataclass(frozen=True)
class BeliefBase:
    """Base de crenças formada pelas alocações da solução original."""

    beliefs: tuple[Belief, ...]

    @classmethod
    def from_solution(
        cls,
        solution: TimetableSolution,
    ) -> "BeliefBase":
        """Cria uma crença para cada alocação da solução original."""

        beliefs = tuple(
            Belief(
                id=(
                    f"keep::{assignment.course_id}"
                    f"::{assignment.timeslot_id}"
                    f"::{assignment.room_id}"
                ),
                assignment=assignment,
            )
            for assignment in solution.assignments
        )

        return cls(beliefs=beliefs)