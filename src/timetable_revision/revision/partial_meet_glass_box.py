from collections.abc import Sequence

from timetable_revision.revision.partial_meet_black_box import (
    BlackBoxRemainderFinder,
)
from timetable_revision.sat.oracle import (
    CNF,
    SATOracle,
)


class GlassBoxRemainderFinder:
    """
    Encontra um remainder maximal consistente usando
    UNSAT cores fornecidos pelo SAT solver.

    A estratégia permanece inteiramente baseada em SAT.

    Em vez de remover crenças sequencialmente sem
    informação sobre o conflito, começamos com todas
    as crenças ativas e utilizamos o UNSAT core para
    identificar quais seletores participam de uma
    inconsistência.

    Removemos progressivamente seletores pertencentes
    aos cores até obter consistência.

    Depois, tentamos recolocar os seletores removidos.
    Essa etapa garante que o conjunto retornado seja
    maximal por inclusão.

    O resultado é, portanto, um remainder válido.

    Esta classe não utiliza MaxSAT.
    """

    def __init__(
        self,
        oracle: SATOracle,
    ) -> None:
        self.oracle = oracle

        # Fallback defensivo para um SATOracle que
        # eventualmente não forneça UNSAT cores.
        self.black_box_fallback = (
            BlackBoxRemainderFinder(
                oracle
            )
        )

    def find_one(
        self,
        clauses: CNF,
        selectors: Sequence[int],
        required_selectors: Sequence[int] = (),
    ) -> tuple[int, ...] | None:
        """
        Encontra um remainder maximal consistente.

        required_selectors representa crenças que
        obrigatoriamente devem pertencer ao remainder.

        Retorna None quando não existe conjunto
        consistente contendo todas as crenças
        obrigatórias.
        """

        all_selectors = tuple(
            dict.fromkeys(selectors)
        )

        required = tuple(
            dict.fromkeys(required_selectors)
        )

        all_selector_set = set(
            all_selectors
        )

        required_set = set(
            required
        )

        if not required_set.issubset(
            all_selector_set
        ):
            raise ValueError(
                "Todos os required_selectors devem "
                "pertencer ao conjunto de selectors."
            )

        # Primeiro verificamos se somente as crenças
        # obrigatórias já produzem inconsistência.
        required_result = self.oracle.solve(
            clauses=clauses,
            assumptions=required,
        )

        if not required_result.satisfiable:
            return None

        # Começamos tentando preservar toda a base.
        retained = list(
            all_selectors
        )

        result = self.oracle.solve(
            clauses=clauses,
            assumptions=tuple(retained),
        )

        if result.satisfiable:
            return tuple(
                retained
            )

        removed: list[int] = []

        # -------------------------------------------------
        # CORE-GUIDED REDUCTION
        # -------------------------------------------------
        #
        # Enquanto a base ativa for inconsistente,
        # utilizamos o UNSAT core para escolher uma
        # crença realmente envolvida no conflito.
        # -------------------------------------------------

        while not result.satisfiable:
            core = result.unsat_core

            if not core:
                return (
                    self.black_box_fallback.find_one(
                        clauses=clauses,
                        selectors=all_selectors,
                        required_selectors=required,
                    )
                )

            core_set = set(
                core
            )

            removable_from_core = [
                selector
                for selector in retained
                if (
                    selector in core_set
                    and selector not in required_set
                )
            ]

            # Se o core contiver apenas crenças
            # obrigatórias, teríamos uma inconsistência
            # entre required_selectors. Como já testamos
            # esse caso acima, usamos o Black-Box como
            # fallback defensivo.
            if not removable_from_core:
                return (
                    self.black_box_fallback.find_one(
                        clauses=clauses,
                        selectors=all_selectors,
                        required_selectors=required,
                    )
                )

            # Escolha determinística.
            #
            # Removemos o último seletor do core de
            # acordo com a ordem original da base.
            selector_to_remove = (
                removable_from_core[-1]
            )

            retained.remove(
                selector_to_remove
            )

            removed.append(
                selector_to_remove
            )

            result = self.oracle.solve(
                clauses=clauses,
                assumptions=tuple(retained),
            )

        # -------------------------------------------------
        # REGROW
        # -------------------------------------------------
        #
        # O conjunto agora é consistente, mas ainda pode
        # não ser maximal.
        #
        # Tentamos recolocar cada crença removida.
        #
        # Se recolocá-la causa UNSAT agora, continuará
        # causando UNSAT após outras crenças serem
        # adicionadas, devido à monotonicidade.
        # -------------------------------------------------

        retained_set = set(
            retained
        )

        for selector in reversed(
            removed
        ):
            candidate_set = (
                retained_set
                | {selector}
            )

            candidate = tuple(
                current
                for current in all_selectors
                if current in candidate_set
            )

            candidate_result = self.oracle.solve(
                clauses=clauses,
                assumptions=candidate,
            )

            if candidate_result.satisfiable:
                retained_set.add(
                    selector
                )

        # Preserva a ordem original da base.
        return tuple(
            selector
            for selector in all_selectors
            if selector in retained_set
        )