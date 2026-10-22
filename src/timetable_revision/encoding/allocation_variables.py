from dataclasses import dataclass
from typing import TypeAlias

import pandas as pd

from timetable_revision.domain.sigaa import Meeting


@dataclass(frozen=True)
class AllocationAtom:
    course_code: str
    section_code: str
    meeting: Meeting
    professor: str


@dataclass(frozen=True)
class ProfessorAtom:
    course_code: str
    section_code: str
    professor: str


@dataclass(frozen=True)
class TimeAtom:
    course_code: str
    section_code: str
    meeting_index: int
    meeting: Meeting


@dataclass(frozen=True)
class RoomAtom:
    course_code: str
    section_code: str
    meeting_index: int
    room: str


def _parse_meeting(value: str) -> Meeting:
    day, time_range = value.split(" ", 1)
    start_time, end_time = time_range.split("-", 1)

    return Meeting(
        day=day.strip(),
        start_time=start_time.strip(),
        end_time=end_time.strip(),
    )


class AllocationVariableMap:
    def __init__(
        self,
        candidates: pd.DataFrame,
    ):
        self._atom_to_variable = {}
        self._variable_to_atom = {}

        unique_candidates = (
            candidates[
                [
                    "disciplina",
                    "turma",
                    "horario",
                    "docente_candidato",
                ]
            ]
            .drop_duplicates()
        )

        for variable, row in enumerate(
            unique_candidates.itertuples(
                index=False
            ),
            start=1,
        ):
            atom = AllocationAtom(
                course_code=row.disciplina,
                section_code=row.turma,
                meeting=_parse_meeting(
                    row.horario
                ),
                professor=row.docente_candidato,
            )

            self._atom_to_variable[
                atom
            ] = variable

            self._variable_to_atom[
                variable
            ] = atom

    def get_variable(
        self,
        atom: AllocationAtom,
    ) -> int:
        return self._atom_to_variable[
            atom
        ]

    def get_atom(
        self,
        variable: int,
    ) -> AllocationAtom:
        return self._variable_to_atom[
            variable
        ]

    def __len__(self) -> int:
        return len(
            self._atom_to_variable
        )


AllocationDecisionAtom: TypeAlias = (
    ProfessorAtom
    | TimeAtom
    | RoomAtom
)


class AllocationDecisionVariableMap:
    def __init__(
        self,
        professor_candidates: pd.DataFrame,
        time_candidates: pd.DataFrame,
        room_candidates: pd.DataFrame
        | None = None,
    ):
        self._atom_to_variable: dict[
            AllocationDecisionAtom,
            int,
        ] = {}

        self._variable_to_atom: dict[
            int,
            AllocationDecisionAtom,
        ] = {}

        next_variable = 1

        unique_professors = (
            professor_candidates[
                [
                    "disciplina",
                    "turma",
                    "docente_candidato",
                ]
            ]
            .drop_duplicates()
        )

        for row in (
            unique_professors.itertuples(
                index=False
            )
        ):
            atom = ProfessorAtom(
                course_code=row.disciplina,
                section_code=row.turma,
                professor=(
                    row.docente_candidato
                ),
            )

            self._register(
                atom,
                next_variable,
            )

            next_variable += 1

        unique_times = (
            time_candidates[
                [
                    "disciplina",
                    "turma",
                    "meeting_index",
                    "horario_candidato",
                ]
            ]
            .drop_duplicates()
        )

        for row in unique_times.itertuples(
            index=False
        ):
            atom = TimeAtom(
                course_code=row.disciplina,
                section_code=row.turma,
                meeting_index=int(
                    row.meeting_index
                ),
                meeting=_parse_meeting(
                    row.horario_candidato
                ),
            )

            self._register(
                atom,
                next_variable,
            )

            next_variable += 1

        if room_candidates is not None:
            unique_rooms = (
                room_candidates[
                    [
                        "disciplina",
                        "turma",
                        "meeting_index",
                        "sala",
                    ]
                ]
                .drop_duplicates()
            )

            for row in (
                unique_rooms.itertuples(
                    index=False
                )
            ):
                atom = RoomAtom(
                    course_code=(
                        row.disciplina
                    ),
                    section_code=row.turma,
                    meeting_index=int(
                        row.meeting_index
                    ),
                    room=row.sala,
                )

                self._register(
                    atom,
                    next_variable,
                )

                next_variable += 1

    def _register(
        self,
        atom: AllocationDecisionAtom,
        variable: int,
    ) -> None:
        if atom in self._atom_to_variable:
            raise ValueError(
                "Átomo duplicado no mapa "
                f"de variáveis: {atom}"
            )

        self._atom_to_variable[
            atom
        ] = variable

        self._variable_to_atom[
            variable
        ] = atom

    def get_variable(
        self,
        atom: AllocationDecisionAtom,
    ) -> int:
        return self._atom_to_variable[
            atom
        ]

    def get_atom(
        self,
        variable: int,
    ) -> AllocationDecisionAtom:
        return self._variable_to_atom[
            variable
        ]

    def __len__(self) -> int:
        return len(
            self._atom_to_variable
        )