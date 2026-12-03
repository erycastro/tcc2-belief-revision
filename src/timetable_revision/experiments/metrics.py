"""Metricas de desempenho das revisoes."""

from timetable_revision.sat.pysat_oracle import PySATOracle


_SAT_METRIC_FIELDS = (
    "sat_solver_builds",
    "sat_solver_reuses",
    "sat_solve_calls",
    "sat_sat_results",
    "sat_unsat_results",
    "sat_core_extractions",
    "sat_core_literals_total",
    "sat_max_core_size",
    "sat_assumptions_total",
    "sat_max_assumptions",
    "cnf_clauses",
    "cnf_variables",
    "cnf_clauses_loaded_total",
    "cnf_normalization_seconds",
    "sat_solver_bootstrap_seconds",
    "sat_solve_seconds",
    "sat_mean_solve_seconds",
    "sat_oracle_seconds",
    "non_oracle_seconds",
)


def _unavailable_sat_metrics() -> dict[str, None]:
    """Nao reporta como zero metricas nao instrumentadas pelo RC2."""
    return dict.fromkeys(_SAT_METRIC_FIELDS)


def _collect_sat_metrics(
    runtime_seconds: float,
) -> dict:
    """Coleta metricas registradas pelo PySATOracle."""
    metrics = PySATOracle.global_metrics_snapshot()

    oracle_seconds = float(
        metrics["oracle_seconds"]
    )

    non_oracle_seconds = max(
        0.0,
        runtime_seconds - oracle_seconds,
    )

    return {
        "sat_solver_builds": int(
            metrics["solver_builds"]
        ),
        "sat_solver_reuses": int(
            metrics["solver_reuses"]
        ),
        "sat_solve_calls": int(
            metrics["solve_calls"]
        ),
        "sat_sat_results": int(
            metrics["sat_results"]
        ),
        "sat_unsat_results": int(
            metrics["unsat_results"]
        ),
        "sat_core_extractions": int(
            metrics["core_extractions"]
        ),
        "sat_core_literals_total": int(
            metrics["core_literals_total"]
        ),
        "sat_max_core_size": int(
            metrics["max_core_size"]
        ),
        "sat_assumptions_total": int(
            metrics["assumptions_total"]
        ),
        "sat_max_assumptions": int(
            metrics["max_assumptions"]
        ),
        "cnf_clauses": int(
            metrics["cnf_clauses"]
        ),
        "cnf_variables": int(
            metrics["cnf_variables"]
        ),
        "cnf_clauses_loaded_total": int(
            metrics["clauses_loaded_total"]
        ),
        "cnf_normalization_seconds": float(
            metrics["cnf_normalization_seconds"]
        ),
        "sat_solver_bootstrap_seconds": float(
            metrics["solver_bootstrap_seconds"]
        ),
        "sat_solve_seconds": float(
            metrics["solve_seconds"]
        ),
        "sat_mean_solve_seconds": float(
            metrics["mean_solve_seconds"]
        ),
        "sat_oracle_seconds": oracle_seconds,
        "non_oracle_seconds": non_oracle_seconds,
    }


def empty_metrics() -> dict:
    return {
        "runtime_seconds": None,
        **_unavailable_sat_metrics(),
        "total_changes": None,
        "normalized_hamming_distance": None,
        "hamming_per_perturbation": None,
        "professor_changes": None,
        "time_changes": None,
        "room_changes": None,
        "total_decisions": None,
        "changed_sections": None,
        "legacy_change_records": None,
        "maxsat_optimal_cost": None,
        "maxsat_secondary_optimal_cost": None,
        "maxsat_weighted_cost": None,
    }


def collect_metrics(
    family: str,
    runtime_seconds: float,
) -> dict:
    if family == "maxsat":
        return _unavailable_sat_metrics()

    return _collect_sat_metrics(
        runtime_seconds
    )
