from dataclasses import dataclass
from typing import Protocol, Sequence


Clause = Sequence[int]
CNF = Sequence[Clause]


@dataclass(frozen=True)
class SATResult:
    """Resultado de uma chamada a um solucionador SAT."""

    satisfiable: bool
    model: tuple[int, ...] | None = None
    unsat_core: tuple[int, ...] | None = None


class SATOracle(Protocol):
    """Interface esperada para qualquer solucionador SAT."""

    def solve(
        self,
        clauses: CNF,
        assumptions: Sequence[int] = (),
    ) -> SATResult:
        """Resolve uma fórmula CNF, possivelmente sob assumptions."""

        ...