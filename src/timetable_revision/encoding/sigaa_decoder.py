from timetable_revision.domain.sigaa import (
    CourseSection,
    SigaaInput,
)
from timetable_revision.encoding.sigaa_variables import (
    SigaaVariableMap,
)


class SigaaDecoder:
    def __init__(
        self,
        sigaa_input: SigaaInput,
        variable_map: SigaaVariableMap,
    ):
        self.sigaa_input = sigaa_input
        self.variable_map = variable_map

    def decode(
        self,
        model: tuple[int, ...],
    ) -> SigaaInput:
        meetings_by_section = {
            (
                section.course_code,
                section.section_code,
            ): []
            for section in self.sigaa_input.sections
        }

        for literal in model:
            if literal <= 0:
                continue

            # As variáveis do domínio são 1..len(variable_map).
            # Seletores aparecem depois delas.
            if literal > len(self.variable_map):
                continue

            atom = self.variable_map.get_atom(
                literal
            )

            key = (
                atom.course_code,
                atom.section_code,
            )

            meetings_by_section[key].append(
                atom.meeting
            )

        revised_sections = []

        for section in self.sigaa_input.sections:
            key = (
                section.course_code,
                section.section_code,
            )

            revised_sections.append(
                CourseSection(
                    course_code=section.course_code,
                    section_code=section.section_code,
                    professor=section.professor,
                    meetings=tuple(
                        meetings_by_section[key]
                    ),
                    enrolled=section.enrolled,
                    capacity=section.capacity,
                )
            )

        return SigaaInput(
            sections=tuple(revised_sections)
        )