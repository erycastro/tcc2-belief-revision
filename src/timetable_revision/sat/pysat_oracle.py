from collections.abc import Sequence
from time import perf_counter
from typing import ClassVar

from pysat.solvers import Solver

from timetable_revision.sat.oracle import (
    CNF,
    SATResult,
)


class PySATOracle:
    """
    Adaptador entre o projeto e os solucionadores
    do PySAT.

    O solver é mantido de forma incremental enquanto
    a mesma instância de CNF é consultada.

    Além da resolução SAT, a classe mantém métricas
    globais de instrumentação. Essas métricas podem
    ser zeradas antes de cada execução experimental
    e consultadas ao final da execução.
    """

    _global_metrics: ClassVar[
        dict[str, int | float]
    ] = {}

    def __init__(
        self,
        solver_name: str = "g3",
    ) -> None:
        """
        Inicializa o adaptador.

        O nome "g3" corresponde ao Glucose 3.
        """

        self.solver_name = solver_name

        self._solver: Solver | None = None
        self._loaded_clauses: CNF | None = None

        if not self._global_metrics:
            self.reset_global_metrics()

    @classmethod
    def reset_global_metrics(
        cls,
    ) -> None:
        """
        Zera as métricas acumuladas pelos oracles.

        O runner experimental chama este método antes
        de cada execução para obter métricas isoladas
        por algoritmo e cenário.
        """

        cls._global_metrics = {
            "solver_builds": 0,
            "solver_reuses": 0,
            "solve_calls": 0,
            "sat_results": 0,
            "unsat_results": 0,
            "core_extractions": 0,
            "core_literals_total": 0,
            "max_core_size": 0,
            "assumptions_total": 0,
            "max_assumptions": 0,
            "cnf_clauses": 0,
            "cnf_variables": 0,
            "clauses_loaded_total": 0,
            "cnf_normalization_seconds": 0.0,
            "solver_bootstrap_seconds": 0.0,
            "solve_seconds": 0.0,
            "oracle_seconds": 0.0,
        }

    @classmethod
    def global_metrics_snapshot(
        cls,
    ) -> dict[str, int | float]:
        """
        Retorna uma cópia das métricas acumuladas.

        Também calcula o tempo médio por chamada
        efetiva ao SAT solver.
        """

        snapshot = dict(
            cls._global_metrics
        )

        solve_calls = int(
            snapshot["solve_calls"]
        )

        if solve_calls > 0:
            mean_solve_seconds = (
                float(
                    snapshot[
                        "solve_seconds"
                    ]
                )
                / solve_calls
            )
        else:
            mean_solve_seconds = 0.0

        snapshot[
            "mean_solve_seconds"
        ] = mean_solve_seconds

        return snapshot

    def _ensure_solver(
        self,
        clauses: CNF,
    ) -> Solver:
        """
        Garante que existe um solver carregado com
        a CNF fornecida.

        Enquanto o mesmo objeto de cláusulas for usado,
        o solver é reutilizado. Dessa forma, cláusulas
        aprendidas podem ser preservadas entre consultas
        com assumptions diferentes.
        """

        metrics = type(
            self
        )._global_metrics

        if (
            self._solver is not None
            and self._loaded_clauses
            is clauses
        ):
            metrics[
                "solver_reuses"
            ] += 1

            return self._solver

        self.close()

        normalization_start = (
            perf_counter()
        )

        normalized_clauses = [
            list(clause)
            for clause in clauses
        ]

        normalization_seconds = (
            perf_counter()
            - normalization_start
        )

        bootstrap_start = (
            perf_counter()
        )

        solver = Solver(
            name=self.solver_name,
            bootstrap_with=(
                normalized_clauses
            ),
        )

        bootstrap_seconds = (
            perf_counter()
            - bootstrap_start
        )

        self._solver = solver
        self._loaded_clauses = clauses

        clause_count = len(
            normalized_clauses
        )

        variable_count = (
            solver.nof_vars()
        )

        metrics[
            "solver_builds"
        ] += 1

        metrics[
            "cnf_normalization_seconds"
        ] += normalization_seconds

        metrics[
            "solver_bootstrap_seconds"
        ] += bootstrap_seconds

        metrics[
            "clauses_loaded_total"
        ] += clause_count

        metrics[
            "cnf_clauses"
        ] = max(
            int(
                metrics[
                    "cnf_clauses"
                ]
            ),
            clause_count,
        )

        metrics[
            "cnf_variables"
        ] = max(
            int(
                metrics[
                    "cnf_variables"
                ]
            ),
            variable_count,
        )

        return solver

    def solve(
        self,
        clauses: CNF,
        assumptions: Sequence[int] = (),
    ) -> SATResult:
        """
        Resolve uma fórmula CNF usando o solver
        configurado.

        Consultas consecutivas sobre a mesma CNF
        reutilizam o mesmo solver e variam apenas
        as assumptions.
        """

        metrics = type(
            self
        )._global_metrics

        oracle_start = (
            perf_counter()
        )

        try:
            solver = self._ensure_solver(
                clauses
            )

            normalized_assumptions = list(
                assumptions
            )

            assumption_count = len(
                normalized_assumptions
            )

            metrics[
                "assumptions_total"
            ] += assumption_count

            metrics[
                "max_assumptions"
            ] = max(
                int(
                    metrics[
                        "max_assumptions"
                    ]
                ),
                assumption_count,
            )

            solve_start = (
                perf_counter()
            )

            satisfiable = solver.solve(
                assumptions=(
                    normalized_assumptions
                ),
            )

            solve_seconds = (
                perf_counter()
                - solve_start
            )

            metrics[
                "solve_calls"
            ] += 1

            metrics[
                "solve_seconds"
            ] += solve_seconds

            if satisfiable:
                metrics[
                    "sat_results"
                ] += 1

                model = solver.get_model()

                return SATResult(
                    satisfiable=True,
                    model=(
                        tuple(model)
                        if model is not None
                        else ()
                    ),
                )

            metrics[
                "unsat_results"
            ] += 1

            unsat_core = None

            if normalized_assumptions:
                core = solver.get_core()

                if core is not None:
                    unsat_core = tuple(
                        core
                    )

                    core_size = len(
                        unsat_core
                    )

                    metrics[
                        "core_extractions"
                    ] += 1

                    metrics[
                        "core_literals_total"
                    ] += core_size

                    metrics[
                        "max_core_size"
                    ] = max(
                        int(
                            metrics[
                                "max_core_size"
                            ]
                        ),
                        core_size,
                    )

            return SATResult(
                satisfiable=False,
                model=None,
                unsat_core=unsat_core,
            )

        finally:
            metrics[
                "oracle_seconds"
            ] += (
                perf_counter()
                - oracle_start
            )

    def close(self) -> None:
        """
        Libera explicitamente os recursos do solver.
        """

        if self._solver is not None:
            self._solver.delete()

        self._solver = None
        self._loaded_clauses = None

    def __del__(self) -> None:
        """
        Proteção adicional para liberar o solver quando
        o oracle deixar de existir.
        """

        try:
            self.close()
        except Exception:
            # Durante o encerramento do interpretador
            # alguns objetos importados podem já ter
            # sido destruídos.
            pass