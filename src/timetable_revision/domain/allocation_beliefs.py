from dataclasses import dataclass
from typing import TypeAlias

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


@dataclass(frozen=True)
class ProfessorAllocationBelief:
    id: str
    course_code: str
    section_code: str
    professor: str
    weight: int = 1


@dataclass(frozen=True)
class TimeAllocationBelief:
    id: str
    course_code: str
    section_code: str
    meeting_index: int
    meeting: Meeting
    weight: int = 1


@dataclass(frozen=True)
class RoomAllocationBelief:
    id: str
    course_code: str
    section_code: str
    meeting_index: int
    room: str
    weight: int = 1


AllocationDecisionBelief: TypeAlias = (
    ProfessorAllocationBelief
    | TimeAllocationBelief
    | RoomAllocationBelief
)


@dataclass(frozen=True)
class AllocationDecisionBeliefBase:
    beliefs: tuple[
        AllocationDecisionBelief,
        ...,
    ]

    @classmethod
    def from_allocations(
        cls,
        allocations: pd.DataFrame,
    ) -> "AllocationDecisionBeliefBase":
        indexed = allocations.copy()

        indexed["meeting_index"] = (
            indexed.groupby(
                [
                    "disciplina",
                    "turma",
                ],
                sort=False,
            )
            .cumcount()
        )

        beliefs = []

        grouped = indexed.groupby(
            [
                "disciplina",
                "turma",
            ],
            sort=False,
        )

        for (
            course_code,
            section_code,
        ), group in grouped:
            professors = (
                group["docente_atual"]
                .drop_duplicates()
                .tolist()
            )

            if len(professors) != 1:
                raise ValueError(
                    "Uma turma da solução original "
                    "deve possuir exatamente um docente."
                )

            professor = professors[0]

            beliefs.append(
                ProfessorAllocationBelief(
                    id=(
                        "keep-professor::"
                        f"{course_code}"
                        f"::{section_code}"
                        f"::{professor}"
                    ),
                    course_code=course_code,
                    section_code=section_code,
                    professor=professor,
                )
            )

            for row in group.itertuples(
                index=False
            ):
                day, time_range = (
                    row.horario.split(
                        " ",
                        1,
                    )
                )

                start_time, end_time = (
                    time_range.split(
                        "-",
                        1,
                    )
                )

                meeting = Meeting(
                    day=day.strip(),
                    start_time=(
                        start_time.strip()
                    ),
                    end_time=(
                        end_time.strip()
                    ),
                )

                meeting_index = int(
                    row.meeting_index
                )

                beliefs.append(
                    TimeAllocationBelief(
                        id=(
                            "keep-time::"
                            f"{course_code}"
                            f"::{section_code}"
                            f"::{meeting_index}"
                            f"::{meeting.day}"
                            f"::{meeting.start_time}"
                            f"::{meeting.end_time}"
                        ),
                        course_code=(
                            course_code
                        ),
                        section_code=(
                            section_code
                        ),
                        meeting_index=(
                            meeting_index
                        ),
                        meeting=meeting,
                    )
                )

                if (
                    "sala" in indexed.columns
                    and hasattr(row, "sala")
                    and pd.notna(row.sala)
                    and str(row.sala).strip()
                ):
                    room = str(
                        row.sala
                    ).strip()

                    beliefs.append(
                        RoomAllocationBelief(
                            id=(
                                "keep-room::"
                                f"{course_code}"
                                f"::{section_code}"
                                f"::{meeting_index}"
                                f"::{room}"
                            ),
                            course_code=(
                                course_code
                            ),
                            section_code=(
                                section_code
                            ),
                            meeting_index=(
                                meeting_index
                            ),
                            room=room,
                        )
                    )

        return cls(
            beliefs=tuple(beliefs)
        )