from timetable_revision.domain.allocation_perturbations import (
    AllocationPerturbation,
    ProfessorUnavailable,
)
from timetable_revision.encoding.allocation_variables import (
    AllocationVariableMap,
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