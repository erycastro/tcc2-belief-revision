from itertools import combinations

import pandas as pd

from timetable_revision.domain.sigaa import Meeting
from timetable_revision.encoding.allocation_variables import (
    AllocationAtom,
    AllocationDecisionVariableMap,
    AllocationVariableMap,
    ProfessorAtom,
    RoomAtom,
    TimeAtom,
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


class AllocationDecisionHardConstraintEncoder:
    def __init__(
        self,
        professor_candidates: pd.DataFrame,
        time_candidates: pd.DataFrame,
        variable_map: AllocationDecisionVariableMap,
        room_candidates: pd.DataFrame | None = None,
    ):
        self.professor_candidates = (
            professor_candidates[
                [
                    "disciplina",
                    "turma",
                    "docente_candidato",
                ]
            ]
            .drop_duplicates()
            .copy()
        )

        self.time_candidates = (
            time_candidates[
                [
                    "disciplina",
                    "turma",
                    "meeting_index",
                    "horario_candidato",
                ]
            ]
            .drop_duplicates()
            .copy()
        )

        if room_candidates is None:
            self.room_candidates = None
        else:
            self.room_candidates = (
                room_candidates[
                    [
                        "disciplina",
                        "turma",
                        "meeting_index",
                        "sala",
                    ]
                ]
                .drop_duplicates()
                .copy()
            )

        self.variable_map = variable_map

    def encode(self) -> list[list[int]]:
        clauses = []

        clauses.extend(
            self._encode_professor_conflicts()
        )

        clauses.extend(
            self._encode_exactly_one_professor_per_section()
        )

        clauses.extend(
            self._encode_exactly_one_time_per_meeting()
        )

        clauses.extend(
            self._encode_distinct_times_within_section()
        )

        if self.room_candidates is not None:
            clauses.extend(
                self._encode_exactly_one_room_per_meeting()
            )
            clauses.extend(
                self._encode_room_conflicts()
            )

        return clauses
    def _encode_room_conflicts(
        self,
    ) -> list[list[int]]:
        if self.room_candidates is None:
            return []

        clauses = []

        room_times = (
            self.room_candidates.merge(
                self.time_candidates,
                on=[
                    "disciplina",
                    "turma",
                    "meeting_index",
                ],
                how="inner",
            )
            [
                [
                    "disciplina",
                    "turma",
                    "meeting_index",
                    "sala",
                    "horario_candidato",
                ]
            ]
            .drop_duplicates()
        )

        grouped = room_times.groupby(
            [
                "sala",
                "horario_candidato",
            ],
            sort=False,
        )

        for _, group in grouped:
            rows = list(
                group.itertuples(
                    index=False
                )
            )

            for first, second in combinations(
                rows,
                2,
            ):
                first_occurrence = (
                    first.disciplina,
                    first.turma,
                    int(first.meeting_index),
                )

                second_occurrence = (
                    second.disciplina,
                    second.turma,
                    int(second.meeting_index),
                )

                if (
                    first_occurrence
                    == second_occurrence
                ):
                    continue

                first_room = (
                    self._room_variable_for_row(
                        first
                    )
                )

                second_room = (
                    self._room_variable_for_row(
                        second
                    )
                )

                first_time = (
                    self._time_variable_for_row(
                        first
                    )
                )

                second_time = (
                    self._time_variable_for_row(
                        second
                    )
                )

                clauses.append(
                    [
                        -first_room,
                        -first_time,
                        -second_room,
                        -second_time,
                    ]
                )

        return clauses

    def _professor_variable_for_row(
        self,
        row,
    ) -> int:
        atom = ProfessorAtom(
            course_code=row.disciplina,
            section_code=row.turma,
            professor=row.docente_candidato,
        )

        return self.variable_map.get_variable(
            atom
        )

    def _time_variable_for_row(
        self,
        row,
    ) -> int:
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

        return self.variable_map.get_variable(
            atom
        )

    def _room_variable_for_row(
        self,
        row,
    ) -> int:
        atom = RoomAtom(
            course_code=row.disciplina,
            section_code=row.turma,
            meeting_index=int(
                row.meeting_index
            ),
            room=row.sala,
        )

        return self.variable_map.get_variable(
            atom
        )

    def _encode_exactly_one_professor_per_section(
        self,
    ) -> list[list[int]]:
        clauses = []

        grouped = self.professor_candidates.groupby(
            [
                "disciplina",
                "turma",
            ],
            sort=False,
        )

        for _, group in grouped:
            variables = [
                self._professor_variable_for_row(
                    row
                )
                for row
                in group.itertuples(
                    index=False
                )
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

    def _encode_exactly_one_time_per_meeting(
        self,
    ) -> list[list[int]]:
        clauses = []

        grouped = self.time_candidates.groupby(
            [
                "disciplina",
                "turma",
                "meeting_index",
            ],
            sort=False,
        )

        for _, group in grouped:
            variables = [
                self._time_variable_for_row(
                    row
                )
                for row
                in group.itertuples(
                    index=False
                )
            ]

            # Pelo menos um horário.
            clauses.append(variables)

            # No máximo um horário.
            for first, second in combinations(
                variables,
                2,
            ):
                clauses.append(
                    [-first, -second]
                )

        return clauses

    def _encode_exactly_one_room_per_meeting(
        self,
    ) -> list[list[int]]:
        if self.room_candidates is None:
            return []

        clauses = []

        grouped = self.room_candidates.groupby(
            [
                "disciplina",
                "turma",
                "meeting_index",
            ],
            sort=False,
        )

        for _, group in grouped:
            variables = [
                self._room_variable_for_row(
                    row
                )
                for row
                in group.itertuples(
                    index=False
                )
            ]

            if not variables:
                raise ValueError(
                    "Encontro sem salas candidatas."
                )

            # Pelo menos uma sala.
            clauses.append(variables)

            # No máximo uma sala.
            for first, second in combinations(
                variables,
                2,
            ):
                clauses.append(
                    [-first, -second]
                )

        return clauses

    def _encode_distinct_times_within_section(
        self,
    ) -> list[list[int]]:
        clauses = []

        grouped = self.time_candidates.groupby(
            [
                "disciplina",
                "turma",
                "horario_candidato",
            ],
            sort=False,
        )

        for _, group in grouped:
            rows = list(
                group.itertuples(
                    index=False
                )
            )

            for first, second in combinations(
                rows,
                2,
            ):
                if (
                    int(first.meeting_index)
                    == int(second.meeting_index)
                ):
                    continue

                first_variable = (
                    self._time_variable_for_row(
                        first
                    )
                )

                second_variable = (
                    self._time_variable_for_row(
                        second
                    )
                )

                clauses.append(
                    [
                        -first_variable,
                        -second_variable,
                    ]
                )

        return clauses

    def _encode_professor_conflicts(
        self,
    ) -> list[list[int]]:
        clauses = []

        professor_times = (
            self.professor_candidates.merge(
                self.time_candidates,
                on=[
                    "disciplina",
                    "turma",
                ],
                how="inner",
            )
            [
                [
                    "disciplina",
                    "turma",
                    "docente_candidato",
                    "meeting_index",
                    "horario_candidato",
                ]
            ]
            .drop_duplicates()
        )

        grouped = professor_times.groupby(
            [
                "docente_candidato",
                "horario_candidato",
            ],
            sort=False,
        )

        for _, group in grouped:
            rows = list(
                group.itertuples(
                    index=False
                )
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

                # Conflitos entre encontros da mesma
                # turma já são tratados pela restrição
                # de horários distintos.
                if (
                    first_section
                    == second_section
                ):
                    continue

                first_professor = (
                    self.variable_map.get_variable(
                        ProfessorAtom(
                            course_code=(
                                first.disciplina
                            ),
                            section_code=(
                                first.turma
                            ),
                            professor=(
                                first.docente_candidato
                            ),
                        )
                    )
                )

                second_professor = (
                    self.variable_map.get_variable(
                        ProfessorAtom(
                            course_code=(
                                second.disciplina
                            ),
                            section_code=(
                                second.turma
                            ),
                            professor=(
                                second.docente_candidato
                            ),
                        )
                    )
                )

                first_time = (
                    self._time_variable_for_row(
                        first
                    )
                )

                second_time = (
                    self._time_variable_for_row(
                        second
                    )
                )

                clauses.append(
                    [
                        -first_professor,
                        -first_time,
                        -second_professor,
                        -second_time,
                    ]
                )

        return clauses