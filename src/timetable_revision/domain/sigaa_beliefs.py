from dataclasses import dataclass

from timetable_revision.domain.sigaa import (
    Meeting,
    SigaaInput,
)


@dataclass(frozen=True)
class SigaaBelief:
    id: str
    course_code: str
    section_code: str
    meeting: Meeting
    weight: int = 1


@dataclass(frozen=True)
class SigaaBeliefBase:
    beliefs: tuple[SigaaBelief, ...]

    @classmethod
    def from_sigaa_input(
        cls,
        sigaa_input: SigaaInput,
    ) -> "SigaaBeliefBase":
        beliefs = []

        for section in sigaa_input.sections:
            for meeting in section.meetings:
                belief_id = (
                    f"keep::{section.course_code}"
                    f"::{section.section_code}"
                    f"::{meeting.day}"
                    f"::{meeting.start_time}"
                    f"::{meeting.end_time}"
                )

                beliefs.append(
                    SigaaBelief(
                        id=belief_id,
                        course_code=section.course_code,
                        section_code=section.section_code,
                        meeting=meeting,
                    )
                )

        return cls(
            beliefs=tuple(beliefs)
        )