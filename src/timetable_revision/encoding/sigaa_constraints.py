from itertools import combinations

from timetable_revision.domain.sigaa import (
    Meeting,
    SigaaInput,
)
from timetable_revision.encoding.sigaa_variables import (
    SectionTimeAtom,
    SigaaVariableMap,
)


class SigaaHardConstraintEncoder:
    def __init__(
        self,
        sigaa_input: SigaaInput,
        variable_map: SigaaVariableMap,
    ):
        self.sigaa_input = sigaa_input
        self.variable_map = variable_map

    def encode(self) -> list[list[int]]:
        clauses = []

        clauses.extend(
            self._encode_required_meetings()
        )

        clauses.extend(
            self._encode_professor_conflicts()
        )

        return clauses

    def _encode_professor_conflicts(
        self,
    ) -> list[list[int]]:
        clauses = []

        available_meetings = (
            self._collect_available_meetings()
        )

        sections = self.sigaa_input.sections

        for first_index in range(len(sections)):
            first_section = sections[first_index]

            for second_index in range(
                first_index + 1,
                len(sections),
            ):
                second_section = sections[second_index]

                if (
                    first_section.professor
                    != second_section.professor
                ):
                    continue

                for meeting in available_meetings:
                    first_atom = SectionTimeAtom(
                        course_code=first_section.course_code,
                        section_code=first_section.section_code,
                        meeting=meeting,
                    )

                    second_atom = SectionTimeAtom(
                        course_code=second_section.course_code,
                        section_code=second_section.section_code,
                        meeting=meeting,
                    )

                    first_variable = (
                        self.variable_map.get_variable(
                            first_atom
                        )
                    )

                    second_variable = (
                        self.variable_map.get_variable(
                            second_atom
                        )
                    )

                    clauses.append(
                        [
                            -first_variable,
                            -second_variable,
                        ]
                    )

        return clauses

    def _encode_required_meetings(
        self,
    ) -> list[list[int]]:
        clauses = []

        available_meetings = (
            self._collect_available_meetings()
        )

        for section in self.sigaa_input.sections:
            variables = []

            for meeting in available_meetings:
                atom = SectionTimeAtom(
                    course_code=section.course_code,
                    section_code=section.section_code,
                    meeting=meeting,
                )

                variables.append(
                    self.variable_map.get_variable(atom)
                )

            required = len(section.meetings)

            clauses.extend(
                self._at_least_k(
                    variables,
                    required,
                )
            )

            clauses.extend(
                self._at_most_k(
                    variables,
                    required,
                )
            )

        return clauses

    def _collect_available_meetings(
        self,
    ) -> tuple[Meeting, ...]:
        meetings = []

        for section in self.sigaa_input.sections:
            for meeting in section.meetings:
                if meeting not in meetings:
                    meetings.append(meeting)

        return tuple(meetings)

    @staticmethod
    def _at_most_k(
        variables: list[int],
        k: int,
    ) -> list[list[int]]:
        return [
            [-variable for variable in group]
            for group in combinations(
                variables,
                k + 1,
            )
        ]

    @staticmethod
    def _at_least_k(
        variables: list[int],
        k: int,
    ) -> list[list[int]]:
        group_size = len(variables) - k + 1

        return [
            list(group)
            for group in combinations(
                variables,
                group_size,
            )
        ]