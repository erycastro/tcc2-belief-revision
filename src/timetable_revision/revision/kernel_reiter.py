from collections import deque
from collections.abc import Sequence

from timetable_revision.encoding.beliefs import (
    BeliefEncoder,
)
from timetable_revision.revision.base import (
    UnrevisableBeliefBaseError,
    selectors_to_beliefs,
)
from timetable_revision.revision.hitting_set import (
    minimum_hitting_set,
)
from timetable_revision.revision.kernel import (
    KernelRevisionResult,
)
from timetable_revision.revision.kernel_black_box import (
    BlackBoxKernelFinder,
)
from timetable_revision.sat.oracle import (
    CNF,
    SATOracle,
)


class ReiterKernelFinder:
    """
    Encontra todos os kernels usando uma busca
    guiada por conjuntos de exclusão.

    Cada nó representa um conjunto de seletores
    temporariamente excluídos.

    O BlackBoxKernelFinder encontra um kernel
    minimal entre os seletores ainda disponíveis.
    """

    def __init__(
        self,
        oracle: SATOracle,
    ) -> None:
        self.oracle = oracle

        self.kernel_finder = (
            BlackBoxKernelFinder(
                oracle
            )
        )

    def find_all(
        self,
        clauses: CNF,
        selectors: Sequence[int],
    ) -> tuple[tuple[int, ...], ...]:
        """
        Encontra todos os subconjuntos minimais
        inconsistentes dos seletores fornecidos.
        """

        all_selectors = tuple(
            selectors
        )

        pending = deque(
            [
                frozenset(),
            ]
        )

        visited: set[
            frozenset[int]
        ] = set()

        # Quando uma determinada exclusão deixa
        # todo o restante consistente, qualquer
        # superconjunto dessa exclusão também
        # será consistente.
        consistent_exclusions: list[
            frozenset[int]
        ] = []

        kernels: list[
            tuple[int, ...]
        ] = []

        kernel_sets: set[
            frozenset[int]
        ] = set()

        while pending:
            excluded = pending.popleft()

            if excluded in visited:
                continue

            visited.add(
                excluded
            )

            # Poda regiões que já sabemos serem
            # consistentes.
            if any(
                known_consistent.issubset(
                    excluded
                )
                for known_consistent
                in consistent_exclusions
            ):
                continue

            # Se algum kernel já conhecido ainda
            # está completamente disponível neste
            # ramo, podemos reutilizá-lo.
            kernel = (
                self._find_available_known_kernel(
                    kernels=kernels,
                    excluded=excluded,
                )
            )

            if kernel is None:
                available = tuple(
                    selector
                    for selector
                    in all_selectors
                    if selector not in excluded
                )

                kernel = (
                    self.kernel_finder.find_one(
                        clauses=clauses,
                        selectors=available,
                    )
                )

            # Se não existe kernel entre os
            # seletores disponíveis, a região é
            # consistente.
            if kernel is None:
                consistent_exclusions.append(
                    excluded
                )

                continue

            kernel_set = frozenset(
                kernel
            )

            if (
                kernel_set
                not in kernel_sets
            ):
                kernel_sets.add(
                    kernel_set
                )

                kernels.append(
                    kernel
                )

            # Todo caminho para um kernel diferente
            # precisa excluir pelo menos um elemento
            # deste kernel.
            for selector in kernel:
                child = frozenset(
                    set(excluded)
                    | {selector}
                )

                if child not in visited:
                    pending.append(
                        child
                    )

        return tuple(
            kernels
        )

    @staticmethod
    def _find_available_known_kernel(
        kernels: Sequence[
            tuple[int, ...]
        ],
        excluded: frozenset[int],
    ) -> tuple[int, ...] | None:
        """
        Retorna um kernel já conhecido que ainda
        esteja completamente disponível no ramo.
        """

        for kernel in kernels:
            kernel_set = frozenset(
                kernel
            )

            if kernel_set.isdisjoint(
                excluded
            ):
                return kernel

        return None


class ReiterKernelRevision:
    """
    Revisão por Kernel usando busca guiada por Reiter
    e descoberta Black-Box de kernels com expand-shrink.

    O operador preserva a mesma semântica geral do
    ExactKernelRevision:

    1. encontra todos os kernels;
    2. calcula uma incisão de cardinalidade mínima;
    3. remove as crenças da incisão;
    4. resolve novamente com as crenças restantes.
    """

    def __init__(
        self,
        oracle: SATOracle,
    ) -> None:
        self.oracle = oracle

        self.kernel_finder = (
            ReiterKernelFinder(
                oracle
            )
        )

    def revise(
        self,
        clauses: CNF,
        belief_encoder: BeliefEncoder,
    ) -> KernelRevisionResult:
        """
        Revisa a base por Kernel utilizando Reiter
        para encontrar os conflitos minimais.
        """

        # H + alpha precisa ser consistente mesmo
        # sem nenhuma crença original ativa.
        background_result = (
            self.oracle.solve(
                clauses=clauses,
                assumptions=(),
            )
        )

        if not background_result.satisfiable:
            raise UnrevisableBeliefBaseError(
                "As restrições protegidas são "
                "inconsistentes mesmo sem nenhuma "
                "crença ativa."
            )

        all_selectors = (
            belief_encoder.assumptions
        )

        # Encontra todos os kernels usando
        # Reiter + Black-Box expand-shrink.
        kernel_selectors = (
            self.kernel_finder.find_all(
                clauses=clauses,
                selectors=all_selectors,
            )
        )

        # A função de incisão escolhe um conjunto
        # de crenças que intercepta todos os kernels.
        #
        # A implementação atual procura um hitting
        # set de cardinalidade mínima.
        if kernel_selectors:
            incision = minimum_hitting_set(
                universe=all_selectors,
                conflict_sets=kernel_selectors,
            )

        else:
            incision = ()

        removed_selector_set = set(
            incision
        )

        retained_selectors = tuple(
            selector
            for selector in all_selectors
            if selector
            not in removed_selector_set
        )

        # Resolve novamente mantendo apenas as
        # crenças que não pertencem à incisão.
        revised_result = (
            self.oracle.solve(
                clauses=clauses,
                assumptions=(
                    retained_selectors
                ),
            )
        )

        if (
            not revised_result.satisfiable
            or revised_result.model is None
        ):
            raise RuntimeError(
                "A incisão calculada não produziu "
                "uma base consistente."
            )

        kernels = tuple(
            selectors_to_beliefs(
                selectors=kernel,
                belief_encoder=belief_encoder,
            )
            for kernel
            in kernel_selectors
        )

        removed_beliefs = (
            selectors_to_beliefs(
                selectors=incision,
                belief_encoder=belief_encoder,
            )
        )

        retained_beliefs = (
            selectors_to_beliefs(
                selectors=retained_selectors,
                belief_encoder=belief_encoder,
            )
        )

        return KernelRevisionResult(
            kernels=kernels,
            removed_beliefs=removed_beliefs,
            retained_beliefs=retained_beliefs,
            model=revised_result.model,
        )