from timetable_revision.experiments.runner import (
    run_experiment,
    run_experiment_with_timeout,
)


def test_runs_small_kernel_experiment():
    result = run_experiment(
        "data/sigaa",
        "kernel",
    )

    assert result.algorithm == "kernel"
    assert result.status == "solved"

    assert result.runtime_seconds >= 0

    assert result.sections == 3
    assert result.beliefs == 6

    assert result.candidate_atoms > 0
    assert result.perturbations == 1

    assert result.section_changes == 1
    assert result.belief_changes == 2


def test_runs_small_partial_meet_experiment():
    result = run_experiment(
        "data/sigaa",
        "partial-meet",
    )

    assert (
        result.algorithm
        == "partial-meet"
    )

    assert result.status == "solved"

    assert result.runtime_seconds >= 0

    assert result.sections == 3
    assert result.beliefs == 6

    assert result.section_changes == 1
    assert result.belief_changes == 2


def test_rejects_unknown_algorithm():
    try:
        run_experiment(
            "data/sigaa",
            "algoritmo-inexistente",
        )

    except ValueError as error:
        assert (
            "Algoritmo não suportado"
            in str(error)
        )

    else:
        raise AssertionError(
            "Era esperado ValueError."
        )

def test_runs_experiment_before_timeout():
    result = run_experiment_with_timeout(
        "data/sigaa",
        "kernel",
        timeout_seconds=30,
    )

    assert result.status == "solved"

    assert result.algorithm == "kernel"

    assert result.sections == 3
    assert result.beliefs == 6

    assert result.section_changes == 1
    assert result.belief_changes == 2


def test_rejects_invalid_timeout():
    try:
        run_experiment_with_timeout(
            "data/sigaa",
            "kernel",
            timeout_seconds=0,
        )

    except ValueError as error:
        assert (
            "timeout_seconds"
            in str(error)
        )

    else:
        raise AssertionError(
            "Era esperado ValueError."
        )

def test_records_logical_instance_size():
    result = run_experiment(
        "data/sigaa",
        "kernel",
    )

    assert result.hard_clauses > 0
    assert result.belief_clauses > 0

    assert (
        result.perturbation_clauses
        > 0
    )

    assert result.sat_variables > 0

    assert result.total_clauses == (
        result.hard_clauses
        + result.belief_clauses
        + result.perturbation_clauses
    )


def test_timeout_preserves_logical_metadata():
    result = run_experiment_with_timeout(
        "data/sigaa",
        "kernel",
        timeout_seconds=30,
    )

    assert result.hard_clauses > 0
    assert result.belief_clauses > 0
    assert result.total_clauses > 0
    assert result.sat_variables > 0

def test_runs_reiter_kernel_experiment():
    result = run_experiment(
        "data/sigaa",
        "kernel-reiter",
    )

    assert result.algorithm == "kernel-reiter"
    assert result.status == "solved"

    assert result.section_changes == 1
    assert result.belief_changes == 2


def test_reiter_kernel_supports_timeout_runner():
    result = run_experiment_with_timeout(
        "data/sigaa",
        "kernel-reiter",
        timeout_seconds=30,
    )

    assert result.algorithm == "kernel-reiter"
    assert result.status == "solved"

    assert result.section_changes == 1
    assert result.belief_changes == 2