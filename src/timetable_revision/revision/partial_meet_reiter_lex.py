
"""Partial Meet Reiter com selecao lexicografica (HD, horarios)."""

from timetable_revision.domain.allocation_beliefs import (
    TimeAllocationBelief,
)
from timetable_revision.revision.base import (
    UnrevisableBeliefBaseError,
    selectors_to_beliefs,
)
from timetable_revision.revision.partial_meet import (
    PartialMeetRevisionResult,
)
from timetable_revision.revision.partial_meet_reiter import (
    ReiterPartialMeetRevision,
)
from timetable_revision.sat.oracle import CNF


class ReiterPartialMeetLexRevision(ReiterPartialMeetRevision):
    """Enumera os mesmos remainders; preserva mais horarios no empate."""

    def revise(
        self,
        clauses: CNF,
        belief_encoder,
    ) -> PartialMeetRevisionResult:

        background = self.oracle.solve(
            clauses=clauses,
            assumptions=(),
        )

        if not background.satisfiable:
            raise UnrevisableBeliefBaseError(
                "As restricoes protegidas sao inconsistentes "
                "mesmo sem crencas ativas."
            )

        selectors = tuple(
            belief_encoder.assumptions
        )

        time_selectors = {
            selector
            for selector in selectors
            if isinstance(
                belief_encoder.belief_for_selector(
                    selector
                ),
                TimeAllocationBelief,
            )
        }

        if not time_selectors:
            raise ValueError(
                "A revisao lexicografica requer crencas de horario."
            )

        # Mesma enumeracao do Partial Meet original.
        remainders = self.remainder_finder.find_all(
            clauses=clauses,
            selectors=selectors,
        )

        if not remainders:
            raise RuntimeError(
                "Nenhum remainder consistente foi encontrado."
            )

        # 1. Maximizar a quantidade total de crencas.
        # 2. Em empate, preservar mais crencas temporais.
        # 3. Em novo empate, manter a ordem de enumeracao.
        selected = max(
            remainders,
            key=lambda remainder: (
                len(remainder),
                sum(
                    s in time_selectors
                    for s in remainder
                ),
            ),
        )

        selected_set = set(selected)

        removed = tuple(
            s for s in selectors
            if s not in selected_set
        )

        revised = self.oracle.solve(
            clauses=clauses,
            assumptions=selected,
        )

        if (
            not revised.satisfiable
            or revised.model is None
        ):
            raise RuntimeError(
                "O remainder lexicografico nao produziu base consistente."
            )

        return PartialMeetRevisionResult(
            remainders=tuple(
                selectors_to_beliefs(
                    selectors=remainder,
                    belief_encoder=belief_encoder,
                )
                for remainder in remainders
            ),
            selected_remainder=selectors_to_beliefs(
                selectors=selected,
                belief_encoder=belief_encoder,
            ),
            removed_beliefs=selectors_to_beliefs(
                selectors=removed,
                belief_encoder=belief_encoder,
            ),
            retained_beliefs=selectors_to_beliefs(
                selectors=selected,
                belief_encoder=belief_encoder,
            ),
            model=revised.model,
        )
