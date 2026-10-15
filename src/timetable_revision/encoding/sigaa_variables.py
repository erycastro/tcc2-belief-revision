from dataclasses import dataclass

from timetable_revision.domain.sigaa import (
    Meeting,
    SigaaInput,
)


@dataclass(frozen=True)
class SectionTimeAtom:
    course_code: str
    section_code: str
    meeting: Meeting


class SigaaVariableMap:
    def __init__(self, sigaa_input: SigaaInput):
        self._atom_to_variable: dict[SectionTimeAtom, int] = {}
        self._variable_to_atom: dict[int, SectionTimeAtom] = {}

        available_meetings = self._collect_available_meetings(
            sigaa_input
        )

        variable = 1

        for section in sigaa_input.sections:
            for meeting in available_meetings:
                atom = SectionTimeAtom(
                    course_code=section.course_code,
                    section_code=section.section_code,
                    meeting=meeting,
                )

                self._atom_to_variable[atom] = variable
                self._variable_to_atom[variable] = atom

                variable += 1

    @staticmethod
    def _collect_available_meetings(
        sigaa_input: SigaaInput,
    ) -> tuple[Meeting, ...]:
        meetings = []

        for section in sigaa_input.sections:
            for meeting in section.meetings:
                if meeting not in meetings:
                    meetings.append(meeting)

        return tuple(meetings)

    def get_variable(
        self,
        atom: SectionTimeAtom,
    ) -> int:
        return self._atom_to_variable[atom]

    def get_atom(
        self,
        variable: int,
    ) -> SectionTimeAtom:
        return self._variable_to_atom[variable]

    def __len__(self) -> int:
        return len(self._atom_to_variable)