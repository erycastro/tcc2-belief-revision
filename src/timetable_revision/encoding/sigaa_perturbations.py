from timetable_revision.domain.sigaa_perturbations import (
    SectionTimeUnavailable,
    SigaaPerturbation,
)
from timetable_revision.encoding.sigaa_variables import (
    SectionTimeAtom,
    SigaaVariableMap,
)


class SigaaPerturbationEncoder:
    def __init__(
        self,
        variable_map: SigaaVariableMap,
    ):
        self.variable_map = variable_map

    def encode(
        self,
        perturbation: SigaaPerturbation,
    ) -> list[list[int]]:
        if isinstance(
            perturbation,
            SectionTimeUnavailable,
        ):
            atom = SectionTimeAtom(
                course_code=perturbation.course_code,
                section_code=perturbation.section_code,
                meeting=perturbation.meeting,
            )

            variable = self.variable_map.get_variable(atom)

            return [[-variable]]

        raise ValueError(
            f"Perturbação não suportada: {perturbation}"
        )