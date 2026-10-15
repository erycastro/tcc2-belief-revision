from collections.abc import Sequence

from timetable_revision.sat.oracle import (
    CNF,
    SATOracle,
)


class BlackBoxKernelFinder:
    """
    Encontra um kernel inconsistente minimal usando
    a estratégia expand-shrink.

    Esta implementação corresponde à ideia Black-Box:
    utiliza apenas consultas de satisfatibilidade ao
    SATOracle, sem depender de funcionalidades internas
    específicas do solver.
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
    ) -> tuple[int, ...] | None:
        """
        Encontra um subconjunto minimal inconsistente
        dentre os seletores fornecidos.

        Retorna None se todo o conjunto fornecido for
        consistente.
        """

        expanded = self._expand(
            clauses=clauses,
            selectors=selectors,
        )

        if expanded is None:
            return None

        return self._shrink(
            clauses=clauses,
            selectors=expanded,
        )

    def _expand(
        self,
        clauses: CNF,
        selectors: Sequence[int],
    ) -> tuple[int, ...] | None:
        """
        Adiciona crenças progressivamente até que
        seja encontrado um conjunto inconsistente.
        """

        expanded: list[int] = []

        for selector in selectors:
            expanded.append(selector)

            result = self.oracle.solve(
                clauses=clauses,
                assumptions=tuple(
                    expanded
                ),
            )

            if not result.satisfiable:
                return tuple(expanded)

        return None

    def _shrink(
        self,
        clauses: CNF,
        selectors: Sequence[int],
    ) -> tuple[int, ...]:
        """
        Remove crenças dispensáveis enquanto o
        conjunto continuar inconsistente.

        Ao final, nenhuma crença restante pode ser
        retirada sem restaurar a consistência.
        """

        shrunk = list(selectors)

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
                shrunk.remove(selector)

        return tuple(shrunk)