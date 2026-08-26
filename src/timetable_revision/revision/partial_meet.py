from collections.abc import Sequence
from dataclasses import dataclass
from itertools import combinations

from timetable_revision.domain.beliefs import Belief
from timetable_revision.encoding.beliefs import BeliefEncoder
from timetable_revision.sat.oracle import CNF, SATOracle


class UnrevisableBeliefBaseError(RuntimeError):
    """
    Indica que as restrições protegidas são inconsistentes
    mesmo sem nenhuma crença da solução original.
    """


@dataclass(frozen=True)
class PartialMeetRevisionResult:
    """Resultado de uma revisão exata por partial meet."""

    remainders: tuple[tuple[Belief, ...], ...]
    selected_remainder: tuple[Belief, ...]
    removed_beliefs: tuple[Belief, ...]
    retained_beliefs: tuple[Belief, ...]
    model: tuple[int, ...]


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
        belief_encoder: BeliefEncoder,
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
            self._selectors_to_beliefs(
                selectors=remainder,
                belief_encoder=belief_encoder,
            )
            for remainder in remainder_selectors
        )

        retained_beliefs = self._selectors_to_beliefs(
            selectors=selected_remainder,
            belief_encoder=belief_encoder,
        )

        removed_beliefs = self._selectors_to_beliefs(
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

    @staticmethod
    def _selectors_to_beliefs(
        selectors: Sequence[int],
        belief_encoder: BeliefEncoder,
    ) -> tuple[Belief, ...]:
        """Converte seletores SAT em crenças."""

        return tuple(
            belief_encoder.belief_for_selector(selector)
            for selector in selectors
        )