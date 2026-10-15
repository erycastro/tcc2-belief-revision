from collections.abc import Sequence

from timetable_revision.sat.oracle import (
    CNF,
    SATOracle,
)


class BlackBoxRemainderFinder:
    """
    Encontra um remainder maximal consistente usando
    expand-shrink sobre o conjunto de crenças removidas.
    """

    def __init__(
        self,
        oracle: SATOracle,
    ) -> None:
        self.oracle = oracle

    def find_one(
        self,
        clauses: CNF,
        selectors: Sequence[int],
        required_selectors: Sequence[int] = (),
    ) -> tuple[int, ...] | None:
        """
        Encontra um remainder maximal consistente.

        required_selectors representa crenças que devem
        obrigatoriamente permanecer no remainder.

        Retorna None se não existir remainder contendo
        todas as crenças obrigatórias.
        """

        all_selectors = tuple(selectors)
        required = tuple(required_selectors)

        all_selector_set = set(all_selectors)

        if not set(required).issubset(
            all_selector_set
        ):
            raise ValueError(
                "Todos os required_selectors devem "
                "pertencer ao conjunto de selectors."
            )

        # Antes de qualquer busca, verifica se as
        # crenças obrigatórias já são inconsistentes.
        required_result = self.oracle.solve(
            clauses=clauses,
            assumptions=required,
        )

        if not required_result.satisfiable:
            return None

        # Se toda a base puder ser mantida, ela já é
        # o remainder maximal.
        full_result = self.oracle.solve(
            clauses=clauses,
            assumptions=all_selectors,
        )

        if full_result.satisfiable:
            return all_selectors

        removed = self._expand(
            clauses=clauses,
            selectors=all_selectors,
            required_selectors=required,
        )

        if removed is None:
            return None

        minimal_removed = self._shrink(
            clauses=clauses,
            selectors=all_selectors,
            removed=removed,
        )

        removed_set = set(
            minimal_removed
        )

        return tuple(
            selector
            for selector in all_selectors
            if selector not in removed_set
        )

    def _expand(
        self,
        clauses: CNF,
        selectors: Sequence[int],
        required_selectors: Sequence[int],
    ) -> tuple[int, ...] | None:
        """
        Remove progressivamente apenas crenças que
        não são obrigatórias, até obter consistência.
        """

        all_selectors = tuple(selectors)

        required_set = set(
            required_selectors
        )

        removable = tuple(
            selector
            for selector in all_selectors
            if selector not in required_set
        )

        removed: list[int] = []

        for selector in removable:
            removed.append(selector)

            removed_set = set(removed)

            retained = tuple(
                current
                for current in all_selectors
                if current not in removed_set
            )

            result = self.oracle.solve(
                clauses=clauses,
                assumptions=retained,
            )

            if result.satisfiable:
                return tuple(removed)

        return None

    def _shrink(
        self,
        clauses: CNF,
        selectors: Sequence[int],
        removed: Sequence[int],
    ) -> tuple[int, ...]:
        """
        Minimiza o conjunto de crenças removidas.

        Se uma crença removida puder ser devolvida
        sem recriar inconsistência, ela deixa de fazer
        parte da remoção.
        """

        all_selectors = tuple(selectors)
        shrunk = list(removed)

        for selector in tuple(removed):
            candidate_removed = tuple(
                current
                for current in shrunk
                if current != selector
            )

            candidate_removed_set = set(
                candidate_removed
            )

            retained = tuple(
                current
                for current in all_selectors
                if current
                not in candidate_removed_set
            )

            result = self.oracle.solve(
                clauses=clauses,
                assumptions=retained,
            )

            if result.satisfiable:
                shrunk.remove(selector)

        return tuple(shrunk)