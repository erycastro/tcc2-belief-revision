from timetable_revision.sat.pysat_oracle import (
    PySATOracle,
)


def test_instrumentation_counts_solver_reuse():
    clauses = [
        [1, 2],
    ]

    PySATOracle.reset_global_metrics()

    oracle = PySATOracle()

    try:
        first_result = oracle.solve(
            clauses=clauses,
            assumptions=(-1,),
        )

        second_result = oracle.solve(
            clauses=clauses,
            assumptions=(-2,),
        )

        assert first_result.satisfiable
        assert second_result.satisfiable

        metrics = (
            PySATOracle
            .global_metrics_snapshot()
        )

        assert metrics[
            "solver_builds"
        ] == 1

        assert metrics[
            "solver_reuses"
        ] == 1

        assert metrics[
            "solve_calls"
        ] == 2

        assert metrics[
            "sat_results"
        ] == 2

        assert metrics[
            "unsat_results"
        ] == 0

        assert metrics[
            "cnf_clauses"
        ] == 1

        assert metrics[
            "cnf_variables"
        ] == 2

        assert metrics[
            "clauses_loaded_total"
        ] == 1

    finally:
        oracle.close()


def test_instrumentation_counts_unsat_core():
    clauses = [
        [-1, -2],
    ]

    PySATOracle.reset_global_metrics()

    oracle = PySATOracle()

    try:
        result = oracle.solve(
            clauses=clauses,
            assumptions=(1, 2),
        )

        assert not result.satisfiable
        assert result.unsat_core is not None

        metrics = (
            PySATOracle
            .global_metrics_snapshot()
        )

        assert metrics[
            "solve_calls"
        ] == 1

        assert metrics[
            "sat_results"
        ] == 0

        assert metrics[
            "unsat_results"
        ] == 1

        assert metrics[
            "core_extractions"
        ] == 1

        assert metrics[
            "core_literals_total"
        ] > 0

        assert metrics[
            "max_core_size"
        ] > 0

        assert metrics[
            "max_assumptions"
        ] == 2

    finally:
        oracle.close()


def test_instrumentation_detects_new_cnf():
    first_clauses = [
        [1],
    ]

    second_clauses = [
        [2],
    ]

    PySATOracle.reset_global_metrics()

    oracle = PySATOracle()

    try:
        first_result = oracle.solve(
            clauses=first_clauses,
        )

        second_result = oracle.solve(
            clauses=second_clauses,
        )

        assert first_result.satisfiable
        assert second_result.satisfiable

        metrics = (
            PySATOracle
            .global_metrics_snapshot()
        )

        assert metrics[
            "solver_builds"
        ] == 2

        assert metrics[
            "solver_reuses"
        ] == 0

        assert metrics[
            "solve_calls"
        ] == 2

        assert metrics[
            "clauses_loaded_total"
        ] == 2

    finally:
        oracle.close()


def test_instrumentation_records_times():
    clauses = [
        [1, 2],
    ]

    PySATOracle.reset_global_metrics()

    oracle = PySATOracle()

    try:
        result = oracle.solve(
            clauses=clauses,
            assumptions=(-1,),
        )

        assert result.satisfiable

        metrics = (
            PySATOracle
            .global_metrics_snapshot()
        )

        assert (
            metrics[
                "cnf_normalization_seconds"
            ]
            >= 0.0
        )

        assert (
            metrics[
                "solver_bootstrap_seconds"
            ]
            >= 0.0
        )

        assert (
            metrics[
                "solve_seconds"
            ]
            >= 0.0
        )

        assert (
            metrics[
                "oracle_seconds"
            ]
            >= metrics[
                "solve_seconds"
            ]
        )

        assert (
            metrics[
                "mean_solve_seconds"
            ]
            >= 0.0
        )

    finally:
        oracle.close()