
"""Kernel Reiter com incisao lexicografica (HD, horarios alterados)."""

from timetable_revision.domain.allocation_beliefs import (
    TimeAllocationBelief,
)
from timetable_revision.revision.base import (
    UnrevisableBeliefBaseError,
    selectors_to_beliefs,
)
from timetable_revision.revision.hitting_set_lex import (
    minimum_lexicographic_hitting_set,
)
from timetable_revision.revision.kernel import (
    KernelRevisionResult,
)
from timetable_revision.revision.kernel_reiter import (
    ReiterKernelRevision,
)
from timetable_revision.sat.oracle import CNF


class ReiterKernelLexRevision(ReiterKernelRevision):
    """Enumera os mesmos kernels; seleciona incisoes por (HD, horarios)."""

    def revise(
        self,
        clauses: CNF,
        belief_encoder,
    ) -> KernelRevisionResult:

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

        time_selectors = tuple(
            selector
            for selector in selectors
            if isinstance(
                belief_encoder.belief_for_selector(
                    selector
                ),
                TimeAllocationBelief,
            )
        )

        if not time_selectors:
            raise ValueError(
                "A revisao lexicografica requer crencas de horario."
            )

        # Mesma enumeracao do Kernel Reiter original.
        kernel_selectors = (
            self.kernel_finder.find_all(
                clauses=clauses,
                selectors=selectors,
            )
        )

        # Nova politica de incisao:
        # 1. menor cardinalidade;
        # 2. menos crencas de horario removidas.
        incision = minimum_lexicographic_hitting_set(
            universe=selectors,
            conflict_sets=kernel_selectors,
            time_selectors=time_selectors,
        )

        removed = set(incision)

        retained = tuple(
            s for s in selectors
            if s not in removed
        )

        revised = self.oracle.solve(
            clauses=clauses,
            assumptions=retained,
        )

        if (
            not revised.satisfiable
            or revised.model is None
        ):
            raise RuntimeError(
                "A incisao lexicografica nao produziu base consistente."
            )

        return KernelRevisionResult(
            kernels=tuple(
                selectors_to_beliefs(
                    selectors=kernel,
                    belief_encoder=belief_encoder,
                )
                for kernel in kernel_selectors
            ),
            removed_beliefs=selectors_to_beliefs(
                selectors=incision,
                belief_encoder=belief_encoder,
            ),
            retained_beliefs=selectors_to_beliefs(
                selectors=retained,
                belief_encoder=belief_encoder,
            ),
            model=revised.model,
        )
