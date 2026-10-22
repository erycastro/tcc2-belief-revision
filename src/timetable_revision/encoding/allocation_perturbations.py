from timetable_revision.domain.allocation_perturbations import (
    AllocationDecisionPerturbation,
    AllocationPerturbation,
    InvalidRoom,
    InvalidTime,
    ProfessorUnavailable,
)

from timetable_revision.encoding.allocation_variables import (
    AllocationDecisionVariableMap,
    AllocationVariableMap,
    ProfessorAtom,
    RoomAtom,
    TimeAtom,
)


class AllocationPerturbationEncoder:
    def __init__(
        self,
        variable_map: AllocationVariableMap,
    ):
        self.variable_map = variable_map

    def encode(
        self,
        perturbation: AllocationPerturbation,
    ) -> list[list[int]]:
        if isinstance(
            perturbation,
            ProfessorUnavailable,
        ):
            return (
                self._encode_professor_unavailable(
                    perturbation
                )
            )

        raise ValueError(
            "Tipo de perturbação não suportado: "
            f"{type(perturbation).__name__}"
        )

    def _encode_professor_unavailable(
        self,
        perturbation: ProfessorUnavailable,
    ) -> list[list[int]]:
        clauses = []

        for variable in range(
            1,
            len(self.variable_map) + 1,
        ):
            atom = self.variable_map.get_atom(
                variable
            )

            if (
                atom.professor
                == perturbation.professor
                and atom.meeting
                == perturbation.meeting
            ):
                clauses.append(
                    [-variable]
                )

        return clauses


class AllocationDecisionPerturbationEncoder:
    def __init__(
        self,
        variable_map: AllocationDecisionVariableMap,
    ):
        self.variable_map = variable_map

    def encode(
        self,
        perturbation: AllocationDecisionPerturbation,
    ) -> list[list[int]]:
        if isinstance(
            perturbation,
            InvalidTime,
        ):
            return self._encode_invalid_time(
                perturbation
            )

        if isinstance(
            perturbation,
            InvalidRoom,
        ):
            return self._encode_invalid_room(
                perturbation
            )

        if isinstance(
            perturbation,
            ProfessorUnavailable,
        ):
            return (
                self._encode_professor_unavailable(
                    perturbation
                )
            )

        raise ValueError(
            "Tipo de perturbação não suportado: "
            f"{type(perturbation).__name__}"
        )

    def _encode_invalid_time(
        self,
        perturbation: InvalidTime,
    ) -> list[list[int]]:
        clauses = []

        for variable in range(
            1,
            len(self.variable_map) + 1,
        ):
            atom = self.variable_map.get_atom(
                variable
            )

            if not isinstance(
                atom,
                TimeAtom,
            ):
                continue

            if (
                atom.course_code
                == perturbation.course_code
                and atom.section_code
                == perturbation.section_code
                and atom.meeting
                == perturbation.meeting
            ):
                clauses.append(
                    [-variable]
                )

        if not clauses:
            raise ValueError(
                "InvalidTime referencia uma turma "
                "ou horário que não pertence ao "
                "domínio experimental: "
                f"{perturbation}"
            )

        return clauses

    def _encode_invalid_room(
        self,
        perturbation: InvalidRoom,
    ) -> list[list[int]]:
        clauses = []

        for variable in range(
            1,
            len(self.variable_map) + 1,
        ):
            atom = self.variable_map.get_atom(
                variable
            )

            if not isinstance(
                atom,
                RoomAtom,
            ):
                continue

            if (
                atom.course_code
                == perturbation.course_code
                and atom.section_code
                == perturbation.section_code
                and atom.room
                == perturbation.room
            ):
                clauses.append(
                    [-variable]
                )

        if not clauses:
            raise ValueError(
                "InvalidRoom referencia uma turma "
                "ou sala que não pertence ao "
                "domínio experimental: "
                f"{perturbation}"
            )

        return clauses

    def _encode_professor_unavailable(
        self,
        perturbation: ProfessorUnavailable,
    ) -> list[list[int]]:
        clauses = []

        professor_variables = []
        time_variables = []

        for variable in range(
            1,
            len(self.variable_map) + 1,
        ):
            atom = self.variable_map.get_atom(
                variable
            )

            if (
                isinstance(
                    atom,
                    ProfessorAtom,
                )
                and atom.professor
                == perturbation.professor
            ):
                professor_variables.append(
                    (
                        atom.course_code,
                        atom.section_code,
                        variable,
                    )
                )

            elif (
                isinstance(
                    atom,
                    TimeAtom,
                )
                and atom.meeting
                == perturbation.meeting
            ):
                time_variables.append(
                    (
                        atom.course_code,
                        atom.section_code,
                        atom.meeting_index,
                        variable,
                    )
                )

        for (
            course_code,
            section_code,
            professor_variable,
        ) in professor_variables:
            for (
                time_course,
                time_section,
                _,
                time_variable,
            ) in time_variables:
                if (
                    time_course != course_code
                    or time_section
                    != section_code
                ):
                    continue

                clauses.append(
                    [
                        -professor_variable,
                        -time_variable,
                    ]
                )

        return clauses