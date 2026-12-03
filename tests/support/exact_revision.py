"""Algoritmos exaustivos de referencia para testes.

Estas implementacoes destinam-se exclusivamente
a validacao em instancias pequenas.
"""

from collections.abc import Sequence
from itertools import combinations

from timetable_revision.revision.base import (
    SelectorEncoder,
    UnrevisableBeliefBaseError,
    selectors_to_beliefs,
)
from timetable_revision.revision.hitting_set import (
    minimum_hitting_set,
)
from timetable_revision.revision.kernel import (
    KernelRevisionResult,
)
from timetable_revision.revision.partial_meet import (
    PartialMeetRevisionResult,
)
from timetable_revision.sat.oracle import (
    CNF,
    SATOracle,
)


class ExactKernelRevision:
    """
    Implementação exata da revisão por kernel.

    Todos os subconjuntos da base de crenças são testados
    para identificar os subconjuntos mínimos inconsistentes.

    Essa implementação possui custo exponencial e será usada
    somente como referência para instâncias pequenas.
    """

    def __init__(self, oracle: SATOracle) -> None:
        self.oracle = oracle

    def revise(
        self,
        clauses: CNF,
        belief_encoder: SelectorEncoder,
    ) -> KernelRevisionResult:
        """
        Revisa a base removendo uma incisão de cardinalidade mínima.
        """

        # Primeiro verifica se H + alpha já é inconsistente,
        # mesmo sem nenhuma crença da solução original.
        background_result = self.oracle.solve(
            clauses=clauses,
            assumptions=(),
        )

        if not background_result.satisfiable:
            raise UnrevisableBeliefBaseError(
                "As restrições protegidas são inconsistentes mesmo "
                "sem nenhuma crença ativa."
            )

        all_selectors = belief_encoder.assumptions

        # Descobre todos os kernels.
        kernel_selectors = self._find_kernels(
            clauses=clauses,
            selectors=all_selectors,
        )

        # Escolhe o menor conjunto de crenças cuja remoção
        # atinge todos os kernels.
        incision = minimum_hitting_set(
            universe=all_selectors,
            conflict_sets=kernel_selectors,
        )

        removed_selector_set = set(incision)

        retained_selectors = tuple(
            selector
            for selector in all_selectors
            if selector not in removed_selector_set
        )

        # Resolve novamente com apenas as crenças preservadas.
        revised_result = self.oracle.solve(
            clauses=clauses,
            assumptions=retained_selectors,
        )

        if (
            not revised_result.satisfiable
            or revised_result.model is None
        ):
            raise RuntimeError(
                "A incisão calculada não produziu uma base consistente."
            )

        kernels = tuple(
            selectors_to_beliefs(
                selectors=kernel,
                belief_encoder=belief_encoder,
            )
            for kernel in kernel_selectors
        )

        removed_beliefs = selectors_to_beliefs(
            selectors=incision,
            belief_encoder=belief_encoder,
        )

        retained_beliefs = selectors_to_beliefs(
            selectors=retained_selectors,
            belief_encoder=belief_encoder,
        )

        return KernelRevisionResult(
            kernels=kernels,
            removed_beliefs=removed_beliefs,
            retained_beliefs=retained_beliefs,
            model=revised_result.model,
        )

    def _find_kernels(
        self,
        clauses: CNF,
        selectors: Sequence[int],
    ) -> tuple[tuple[int, ...], ...]:
        """
        Encontra todos os subconjuntos mínimos de crenças
        que tornam a fórmula inconsistente.
        """

        kernels: list[tuple[int, ...]] = []

        # Começamos pelos subconjuntos menores.
        for size in range(1, len(selectors) + 1):
            for candidate in combinations(selectors, size):
                candidate_set = set(candidate)

                # Se o candidato já contém um kernel conhecido,
                # então ele não pode ser mínimo.
                contains_known_kernel = any(
                    set(kernel).issubset(candidate_set)
                    for kernel in kernels
                )

                if contains_known_kernel:
                    continue

                result = self.oracle.solve(
                    clauses=clauses,
                    assumptions=candidate,
                )

                if not result.satisfiable:
                    kernels.append(candidate)

        return tuple(kernels)


class ExactPartialMeetRevision:
    """
    Implementação exata de revisão por partial meet.

    Enumera subconjuntos da base para encontrar todos os
    subconjuntos maximais consistentes.

    A função de seleção inicial escolhe um remainder de
    cardinalidade máxima.
    """

    def __init__(self, oracle: SATOracle) -> None:
        self.oracle = oracle

    def revise(
        self,
        clauses: CNF,
        belief_encoder: SelectorEncoder,
    ) -> PartialMeetRevisionResult:
        """
        Revisa a base selecionando um remainder que preserve
        o maior número possível de crenças.
        """

        background_result = self.oracle.solve(
            clauses=clauses,
            assumptions=(),
        )

        if not background_result.satisfiable:
            raise UnrevisableBeliefBaseError(
                "As restrições protegidas são inconsistentes mesmo "
                "sem nenhuma crença ativa."
            )

        all_selectors = belief_encoder.assumptions

        remainder_selectors = self._find_remainders(
            clauses=clauses,
            selectors=all_selectors,
        )

        selected_remainder = self._select_remainder(
            remainder_selectors
        )

        selected_set = set(selected_remainder)

        removed_selectors = tuple(
            selector
            for selector in all_selectors
            if selector not in selected_set
        )

        revised_result = self.oracle.solve(
            clauses=clauses,
            assumptions=selected_remainder,
        )

        if (
            not revised_result.satisfiable
            or revised_result.model is None
        ):
            raise RuntimeError(
                "O remainder selecionado não produziu "
                "uma base consistente."
            )

        remainders = tuple(
            selectors_to_beliefs(
                selectors=remainder,
                belief_encoder=belief_encoder,
            )
            for remainder in remainder_selectors
        )

        retained_beliefs = selectors_to_beliefs(
            selectors=selected_remainder,
            belief_encoder=belief_encoder,
        )

        removed_beliefs = selectors_to_beliefs(
            selectors=removed_selectors,
            belief_encoder=belief_encoder,
        )

        return PartialMeetRevisionResult(
            remainders=remainders,
            selected_remainder=retained_beliefs,
            removed_beliefs=removed_beliefs,
            retained_beliefs=retained_beliefs,
            model=revised_result.model,
        )

    def _find_remainders(
        self,
        clauses: CNF,
        selectors: Sequence[int],
    ) -> tuple[tuple[int, ...], ...]:
        """
        Encontra todos os subconjuntos maximais consistentes
        da base de crenças.
        """

        consistent_candidates: list[tuple[int, ...]] = []

        for size in range(len(selectors) + 1):
            for candidate in combinations(selectors, size):
                result = self.oracle.solve(
                    clauses=clauses,
                    assumptions=candidate,
                )

                if result.satisfiable:
                    consistent_candidates.append(candidate)

        remainders: list[tuple[int, ...]] = []

        for candidate in consistent_candidates:
            candidate_set = set(candidate)

            is_maximal = not any(
                candidate_set < set(other)
                for other in consistent_candidates
            )

            if is_maximal:
                remainders.append(candidate)

        return tuple(remainders)

    @staticmethod
    def _select_remainder(
        remainders: Sequence[tuple[int, ...]],
    ) -> tuple[int, ...]:
        """
        Seleciona um remainder de cardinalidade máxima.

        Em caso de empate, mantém o primeiro encontrado.
        """

        if not remainders:
            raise RuntimeError(
                "Nenhum remainder consistente foi encontrado."
            )

        return max(
            remainders,
            key=len,
        )
