from collections import deque
from collections.abc import Sequence

from timetable_revision.encoding.beliefs import (
    BeliefEncoder,
)
from timetable_revision.revision.base import (
    UnrevisableBeliefBaseError,
    selectors_to_beliefs,
)
from timetable_revision.revision.partial_meet import (
    PartialMeetRevisionResult,
)
from timetable_revision.revision.partial_meet_glass_box import (
    GlassBoxRemainderFinder,
)
from timetable_revision.sat.oracle import (
    CNF,
    SATOracle,
)


class ReiterRemainderFinder:
    """
    Encontra todos os remainders maximais consistentes
    usando busca guiada por Reiter.

    Cada nó representa um conjunto de crenças que são
    obrigatórias naquele ramo da busca.

    Para encontrar um remainder contendo essas crenças,
    utiliza GlassBoxRemainderFinder, que explora
    UNSAT cores do SAT solver.

    A implementação permanece baseada exclusivamente
    em SAT; não utiliza MaxSAT.
    """

    def __init__(
        self,
        oracle: SATOracle,
    ) -> None:
        self.oracle = oracle

        self.remainder_finder = (
            GlassBoxRemainderFinder(
                oracle
            )
        )

    def find_all(
        self,
        clauses: CNF,
        selectors: Sequence[int],
    ) -> tuple[tuple[int, ...], ...]:
        """
        Encontra todos os subconjuntos maximais
        consistentes dos seletores fornecidos.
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

        # Se um conjunto de crenças obrigatórias
        # já é impossível, qualquer superconjunto
        # dele também será impossível.
        impossible_required: list[
            frozenset[int]
        ] = []

        remainders: list[
            tuple[int, ...]
        ] = []

        remainder_sets: set[
            frozenset[int]
        ] = set()

        while pending:
            required = pending.popleft()

            if required in visited:
                continue

            visited.add(
                required
            )

            # Poda ramos que contêm um conjunto
            # obrigatório já conhecido como impossível.
            if any(
                impossible.issubset(
                    required
                )
                for impossible
                in impossible_required
            ):
                continue

            # Se um remainder já conhecido contém todas
            # as crenças obrigatórias deste ramo, ele
            # pode ser reutilizado sem nova busca.
            remainder = (
                self._find_compatible_known_remainder(
                    remainders=remainders,
                    required=required,
                )
            )

            if remainder is None:
                required_in_order = tuple(
                    selector
                    for selector in all_selectors
                    if selector in required
                )

                remainder = (
                    self.remainder_finder.find_one(
                        clauses=clauses,
                        selectors=all_selectors,
                        required_selectors=(
                            required_in_order
                        ),
                    )
                )

            # Não existe remainder contendo todas as
            # crenças obrigatórias deste ramo.
            if remainder is None:
                impossible_required.append(
                    required
                )

                continue

            remainder_set = frozenset(
                remainder
            )

            if (
                remainder_set
                not in remainder_sets
            ):
                remainder_sets.add(
                    remainder_set
                )

                remainders.append(
                    remainder
                )

            # Complemento do remainder:
            # crenças que não puderam ser preservadas.
            removed = tuple(
                selector
                for selector in all_selectors
                if selector not in remainder_set
            )

            # Para encontrar outro remainder, pelo
            # menos uma crença removida neste ramo
            # deverá ser obrigatoriamente preservada.
            for selector in removed:
                child = frozenset(
                    set(required)
                    | {selector}
                )

                if child not in visited:
                    pending.append(
                        child
                    )

        return tuple(
            remainders
        )

    @staticmethod
    def _find_compatible_known_remainder(
        remainders: Sequence[
            tuple[int, ...]
        ],
        required: frozenset[int],
    ) -> tuple[int, ...] | None:
        """
        Retorna um remainder já conhecido que contenha
        todas as crenças obrigatórias deste ramo.
        """

        for remainder in remainders:
            remainder_set = frozenset(
                remainder
            )

            if required.issubset(
                remainder_set
            ):
                return remainder

        return None


class ReiterPartialMeetRevision:
    """
    Revisão por Partial Meet usando:

    - busca de Reiter para enumerar remainders;
    - descoberta Glass-Box auxiliada por UNSAT cores;
    - SAT incremental;
    - seleção de remainder de maior cardinalidade.

    Não utiliza MaxSAT.

    Mantém a mesma política da implementação exata:

    1. encontra os remainders maximais;
    2. seleciona um remainder de cardinalidade máxima;
    3. remove as crenças que não pertencem a ele;
    4. resolve novamente com as crenças preservadas.
    """

    def __init__(
        self,
        oracle: SATOracle,
    ) -> None:
        self.oracle = oracle

        self.remainder_finder = (
            ReiterRemainderFinder(
                oracle
            )
        )

    def revise(
        self,
        clauses: CNF,
        belief_encoder: BeliefEncoder,
    ) -> PartialMeetRevisionResult:
        """
        Revisa a base por Partial Meet utilizando
        Reiter e descoberta core-guided de remainders.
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

        remainder_selectors = (
            self.remainder_finder.find_all(
                clauses=clauses,
                selectors=all_selectors,
            )
        )

        selected_remainder = (
            self._select_remainder(
                remainder_selectors
            )
        )

        selected_set = set(
            selected_remainder
        )

        removed_selectors = tuple(
            selector
            for selector in all_selectors
            if selector not in selected_set
        )

        revised_result = (
            self.oracle.solve(
                clauses=clauses,
                assumptions=selected_remainder,
            )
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
            for remainder
            in remainder_selectors
        )

        retained_beliefs = (
            selectors_to_beliefs(
                selectors=selected_remainder,
                belief_encoder=belief_encoder,
            )
        )

        removed_beliefs = (
            selectors_to_beliefs(
                selectors=removed_selectors,
                belief_encoder=belief_encoder,
            )
        )

        return PartialMeetRevisionResult(
            remainders=remainders,
            selected_remainder=retained_beliefs,
            removed_beliefs=removed_beliefs,
            retained_beliefs=retained_beliefs,
            model=revised_result.model,
        )

    @staticmethod
    def _select_remainder(
        remainders: Sequence[
            tuple[int, ...]
        ],
    ) -> tuple[int, ...]:
        """
        Mantém a mesma política da versão exata:
        seleciona um remainder de cardinalidade máxima.

        Em caso de empate, qualquer um dos maiores
        remainders é semanticamente aceitável.
        """

        if not remainders:
            raise RuntimeError(
                "Nenhum remainder consistente "
                "foi encontrado."
            )

        return max(
            remainders,
            key=len,
        )