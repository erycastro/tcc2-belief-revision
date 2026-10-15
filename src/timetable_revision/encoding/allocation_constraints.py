from itertools import combinations

import pandas as pd

from timetable_revision.domain.sigaa import Meeting
from timetable_revision.encoding.allocation_variables import (
    AllocationAtom,
    AllocationVariableMap,
)


def _parse_meeting(value: str) -> Meeting:
    day, time_range = value.split(" ", 1)
    start_time, end_time = time_range.split("-", 1)

    return Meeting(
        day=day.strip(),
        start_time=start_time.strip(),
        end_time=end_time.strip(),
    )


class AllocationHardConstraintEncoder:
    def __init__(
        self,
        candidates: pd.DataFrame,
        variable_map: AllocationVariableMap,
    ):
        self.candidates = (
            candidates[
                [
                    "disciplina",
                    "turma",
                    "horario",
                    "docente_candidato",
                ]
            ]
            .drop_duplicates()
            .copy()
        )

        self.variable_map = variable_map

    def encode(self) -> list[list[int]]:
        clauses = []

        clauses.extend(
            self._encode_exactly_one_professor_per_meeting()
        )

        clauses.extend(
            self._encode_same_professor_for_section()
        )

        clauses.extend(
            self._encode_professor_conflicts()
        )

        return clauses

    def _variable_for_row(
        self,
        row,
    ) -> int:
        atom = AllocationAtom(
            course_code=row.disciplina,
            section_code=row.turma,
            meeting=_parse_meeting(
                row.horario
            ),
            professor=row.docente_candidato,
        )

        return self.variable_map.get_variable(
            atom
        )

    def _encode_exactly_one_professor_per_meeting(
        self,
    ) -> list[list[int]]:
        clauses = []

        grouped = self.candidates.groupby(
            [
                "disciplina",
                "turma",
                "horario",
            ],
            sort=False,
        )

        for _, group in grouped:
            variables = [
                self._variable_for_row(row)
                for row
                in group.itertuples(index=False)
            ]

            # Pelo menos um professor.
            clauses.append(variables)

            # No máximo um professor.
            for first, second in combinations(
                variables,
                2,
            ):
                clauses.append(
                    [-first, -second]
                )

        return clauses

    def _encode_same_professor_for_section(
        self,
    ) -> list[list[int]]:
        clauses = []

        grouped = self.candidates.groupby(
            [
                "disciplina",
                "turma",
                "docente_candidato",
            ],
            sort=False,
        )

        for _, group in grouped:
            variables = [
                self._variable_for_row(row)
                for row
                in group.itertuples(index=False)
            ]

            if len(variables) <= 1:
                continue

            reference = variables[0]

            for variable in variables[1:]:
                clauses.append(
                    [-reference, variable]
                )

                clauses.append(
                    [-variable, reference]
                )

        return clauses

    def _encode_professor_conflicts(
        self,
    ) -> list[list[int]]:
        clauses = []

        grouped = self.candidates.groupby(
            [
                "horario",
                "docente_candidato",
            ],
            sort=False,
        )

        for _, group in grouped:
            rows = list(
                group.itertuples(index=False)
            )

            for first, second in combinations(
                rows,
                2,
            ):
                first_section = (
                    first.disciplina,
                    first.turma,
                )

                second_section = (
                    second.disciplina,
                    second.turma,
                )

                if first_section == second_section:
                    continue

                first_variable = (
                    self._variable_for_row(first)
                )

                second_variable = (
                    self._variable_for_row(second)
                )

                clauses.append(
                    [
                        -first_variable,
                        -second_variable,
                    ]
                )

        return clauses