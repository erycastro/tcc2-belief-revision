from collections.abc import Sequence
from dataclasses import dataclass
from itertools import combinations

from timetable_revision.domain.beliefs import Belief
from timetable_revision.encoding.beliefs import BeliefEncoder
from timetable_revision.revision.hitting_set import minimum_hitting_set
from timetable_revision.sat.oracle import CNF, SATOracle


class UnrevisableBeliefBaseError(RuntimeError):
    """
    Indica que as restrições protegidas já são inconsistentes.

    Nesse caso, remover crenças da base não é suficiente
    para tornar o problema satisfatível.
    """


@dataclass(frozen=True)
class KernelRevisionResult:
    """Resultado de uma revisão exata por kernel."""

    kernels: tuple[tuple[Belief, ...], ...]
    removed_beliefs: tuple[Belief, ...]
    retained_beliefs: tuple[Belief, ...]
    model: tuple[int, ...]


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
        belief_encoder: BeliefEncoder,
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
            self._selectors_to_beliefs(
                selectors=kernel,
                belief_encoder=belief_encoder,
            )
            for kernel in kernel_selectors
        )

        removed_beliefs = self._selectors_to_beliefs(
            selectors=incision,
            belief_encoder=belief_encoder,
        )

        retained_beliefs = self._selectors_to_beliefs(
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

    @staticmethod
    def _selectors_to_beliefs(
        selectors: Sequence[int],
        belief_encoder: BeliefEncoder,
    ) -> tuple[Belief, ...]:
        """Converte seletores SAT novamente em crenças."""

        return tuple(
            belief_encoder.belief_for_selector(selector)
            for selector in selectors
        )