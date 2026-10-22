from collections.abc import Sequence

from timetable_revision.revision.kernel_black_box import (
    BlackBoxKernelFinder,
)
from timetable_revision.sat.oracle import (
    CNF,
    SATOracle,
)


class GlassBoxKernelFinder:
    """
    Encontra um kernel inconsistente minimal usando
    UNSAT cores fornecidos pelo SAT solver.

    Diferentemente da estratégia Black-Box, não é
    necessário construir progressivamente um conjunto
    inconsistente por expand-shrink.

    Primeiro o conjunto completo de assumptions é
    testado. Quando ele é inconsistente, o SAT solver
    fornece um UNSAT core.

    Como o UNSAT core não é necessariamente minimal,
    realizamos uma etapa de shrink apenas sobre esse
    núcleo, normalmente muito menor que o conjunto
    original de crenças.
    """

    def __init__(
        self,
        oracle: SATOracle,
    ) -> None:
        self.oracle = oracle

        # Fallback defensivo para SAT solvers que não
        # forneçam UNSAT core.
        self.black_box_fallback = (
            BlackBoxKernelFinder(
                oracle
            )
        )

    def find_one(
        self,
        clauses: CNF,
        selectors: Sequence[int],
    ) -> tuple[int, ...] | None:
        """
        Retorna um subconjunto minimal inconsistente
        dos seletores fornecidos.

        Retorna None quando todo o conjunto é
        consistente.
        """

        normalized_selectors = tuple(
            dict.fromkeys(selectors)
        )

        result = self.oracle.solve(
            clauses=clauses,
            assumptions=normalized_selectors,
        )

        if result.satisfiable:
            return None

        if not result.unsat_core:
            return (
                self.black_box_fallback.find_one(
                    clauses=clauses,
                    selectors=normalized_selectors,
                )
            )

        core_set = set(
            result.unsat_core
        )

        # Preserva a ordem original dos seletores.
        core = tuple(
            selector
            for selector in normalized_selectors
            if selector in core_set
        )

        if not core:
            return (
                self.black_box_fallback.find_one(
                    clauses=clauses,
                    selectors=normalized_selectors,
                )
            )

        return self._shrink(
            clauses=clauses,
            selectors=core,
        )

    def _shrink(
        self,
        clauses: CNF,
        selectors: Sequence[int],
    ) -> tuple[int, ...]:
        """
        Minimiza por inclusão o UNSAT core.

        Para cada seletor do core, testamos se ele pode
        ser removido mantendo a inconsistência.

        O resultado final é um conjunto inconsistente
        minimal: retirar qualquer elemento restante
        restaura a consistência.
        """

        shrunk = list(
            selectors
        )

        for selector in tuple(selectors):
            candidate = tuple(
                current
                for current in shrunk
                if current != selector
            )

            result = self.oracle.solve(
                clauses=clauses,
                assumptions=candidate,
            )

            if not result.satisfiable:
                shrunk.remove(
                    selector
                )

        return tuple(
            shrunk
        )