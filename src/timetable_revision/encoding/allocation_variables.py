from dataclasses import dataclass

import pandas as pd

from timetable_revision.domain.sigaa import Meeting


@dataclass(frozen=True)
class AllocationAtom:
    course_code: str
    section_code: str
    meeting: Meeting
    professor: str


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
            unique_candidates.itertuples(index=False),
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

            self._atom_to_variable[atom] = variable
            self._variable_to_atom[variable] = atom

    def get_variable(
        self,
        atom: AllocationAtom,
    ) -> int:
        return self._atom_to_variable[atom]

    def get_atom(
        self,
        variable: int,
    ) -> AllocationAtom:
        return self._variable_to_atom[variable]

    def __len__(self) -> int:
        return len(self._atom_to_variable)