from typing import Sequence

from pysat.solvers import Solver

from timetable_revision.sat.oracle import CNF, SATResult


class PySATOracle:
    """Adaptador entre o projeto e os solucionadores do PySAT."""

    def __init__(self, solver_name: str = "g3") -> None:
        """
        Inicializa o adaptador.

        O nome "g3" corresponde ao Glucose 3.
        """

        self.solver_name = solver_name

    def solve(
        self,
        clauses: CNF,
        assumptions: Sequence[int] = (),
    ) -> SATResult:
        """Resolve uma fórmula CNF usando o solver configurado."""

        normalized_clauses = [
            list(clause)
            for clause in clauses
        ]

        normalized_assumptions = list(assumptions)

        solver = Solver(
            name=self.solver_name,
            bootstrap_with=normalized_clauses,
        )

        try:
            satisfiable = solver.solve(
                assumptions=normalized_assumptions,
            )

            if satisfiable:
                model = solver.get_model()

                return SATResult(
                    satisfiable=True,
                    model=tuple(model) if model is not None else (),
                )

            unsat_core = None

            if normalized_assumptions:
                core = solver.get_core()

                if core is not None:
                    unsat_core = tuple(core)

            return SATResult(
                satisfiable=False,
                model=None,
                unsat_core=unsat_core,
            )

        finally:
            solver.delete()