from timetable_revision.domain.sigaa_beliefs import (
    SigaaBelief,
    SigaaBeliefBase,
)
from timetable_revision.encoding.sigaa_variables import (
    SectionTimeAtom,
    SigaaVariableMap,
)


class SigaaBeliefEncoder:
    def __init__(
        self,
        belief_base: SigaaBeliefBase,
        variable_map: SigaaVariableMap,
    ):
        self.belief_base = belief_base
        self.variable_map = variable_map

        self._belief_to_selector: dict[SigaaBelief, int] = {}
        self._selector_to_belief: dict[int, SigaaBelief] = {}

        next_selector = len(variable_map) + 1

        for belief in belief_base.beliefs:
            self._belief_to_selector[belief] = next_selector
            self._selector_to_belief[next_selector] = belief

            next_selector += 1

    def encode(self) -> list[list[int]]:
        clauses = []

        for belief in self.belief_base.beliefs:
            selector = self._belief_to_selector[belief]

            atom = SectionTimeAtom(
                course_code=belief.course_code,
                section_code=belief.section_code,
                meeting=belief.meeting,
            )

            variable = self.variable_map.get_variable(atom)

            clauses.append(
                [-selector, variable]
            )

        return clauses

    @property
    def assumptions(self) -> tuple[int, ...]:
        return tuple(
            self._belief_to_selector[belief]
            for belief in self.belief_base.beliefs
        )

    def selector_for(
        self,
        belief: SigaaBelief,
    ) -> int:
        return self._belief_to_selector[belief]

    def belief_for_selector(
        self,
        selector: int,
    ) -> SigaaBelief:
        return self._selector_to_belief[selector]