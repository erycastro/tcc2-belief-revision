from dataclasses import dataclass

import pandas as pd

from timetable_revision.domain.sigaa import Meeting


@dataclass(frozen=True)
class AllocationBelief:
    id: str
    course_code: str
    section_code: str
    meeting: Meeting
    professor: str
    weight: int = 1


@dataclass(frozen=True)
class AllocationBeliefBase:
    beliefs: tuple[AllocationBelief, ...]

    @classmethod
    def from_allocations(
        cls,
        allocations: pd.DataFrame,
    ) -> "AllocationBeliefBase":
        beliefs = []

        for row in allocations.itertuples(
            index=False
        ):
            day, time_range = (
                row.horario.split(" ", 1)
            )

            start_time, end_time = (
                time_range.split("-", 1)
            )

            meeting = Meeting(
                day=day.strip(),
                start_time=start_time.strip(),
                end_time=end_time.strip(),
            )

            belief = AllocationBelief(
                id=(
                    f"keep::{row.disciplina}"
                    f"::{row.turma}"
                    f"::{meeting.day}"
                    f"::{meeting.start_time}"
                    f"::{meeting.end_time}"
                    f"::{row.docente_atual}"
                ),
                course_code=row.disciplina,
                section_code=row.turma,
                meeting=meeting,
                professor=row.docente_atual,
            )

            beliefs.append(belief)

        return cls(
            beliefs=tuple(beliefs)
        )