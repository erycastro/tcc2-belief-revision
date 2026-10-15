from timetable_revision.domain.allocation_beliefs import (
    AllocationBelief,
    AllocationBeliefBase,
)
from timetable_revision.encoding.allocation_variables import (
    AllocationAtom,
    AllocationVariableMap,
)


class AllocationBeliefEncoder:
    def __init__(
        self,
        belief_base: AllocationBeliefBase,
        variable_map: AllocationVariableMap,
    ):
        self.belief_base = belief_base
        self.variable_map = variable_map

        self._belief_to_selector = {}
        self._selector_to_belief = {}

        next_selector = (
            len(variable_map) + 1
        )

        for belief in belief_base.beliefs:
            self._belief_to_selector[
                belief
            ] = next_selector

            self._selector_to_belief[
                next_selector
            ] = belief

            next_selector += 1

    def encode(self) -> list[list[int]]:
        clauses = []

        for belief in self.belief_base.beliefs:
            selector = self.selector_for(
                belief
            )

            atom = AllocationAtom(
                course_code=belief.course_code,
                section_code=belief.section_code,
                meeting=belief.meeting,
                professor=belief.professor,
            )

            variable = (
                self.variable_map.get_variable(
                    atom
                )
            )

            clauses.append(
                [-selector, variable]
            )

        return clauses

    @property
    def assumptions(self) -> tuple[int, ...]:
        return tuple(
            self._selector_to_belief.keys()
        )

    def selector_for(
        self,
        belief: AllocationBelief,
    ) -> int:
        return self._belief_to_selector[
            belief
        ]

    def belief_for_selector(
        self,
        selector: int,
    ) -> AllocationBelief:
        return self._selector_to_belief[
            selector
        ]