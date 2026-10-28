
"""Testa a inclusao opcional de MaxSAT no runner experimental."""

import pandas as pd

from timetable_revision.domain.allocation_perturbations import (
    InvalidRoom,
)
from timetable_revision.experiments.allocation_runner import (
    run_allocation_experiment,
    run_allocation_experiment_suite,
)
from timetable_revision.experiments.allocation_scenarios import (
    AllocationDecisionScenario,
)


def _inputs():
    sigaa = pd.DataFrame([{
        "disciplina": "QXD0176",
        "disciplina_nome": "APRENDIZADO DE MAQUINA",
        "turma": "01A",
        "docente": "RENAN",
        "horarios": (
            "QUI 10:00-12:00|SEX 10:00-12:00"
        ),
        "matriculados": 30,
        "capacidade": 40,
    }])

    preferences = pd.DataFrame([{
        "disciplina": "QXD0176",
        "docente": "RENAN",
        "prioridade": 1,
    }])

    rooms = pd.DataFrame([
        {
            "sala": "SALA A",
            "capacidade": 40,
        },
        {
            "sala": "SALA B",
            "capacidade": 40,
        },
    ])

    original_allocations = pd.DataFrame([
        {
            "disciplina": "QXD0176",
            "disciplina_nome": "APRENDIZADO DE MAQUINA",
            "turma": "01A",
            "meeting_index": index,
            "horario": horario,
            "docente_atual": "RENAN",
            "sala": "SALA A",
            "matriculados": 30,
            "capacidade": 40,
        }
        for index, horario in enumerate((
            "QUI 10:00-12:00",
            "SEX 10:00-12:00",
        ))
    ])

    scenario = AllocationDecisionScenario(
        scenario_id="invalid-room-maxsat-001",
        seed=42,
        perturbation=InvalidRoom(
            course_code="QXD0176",
            section_code="01A",
            room="SALA A",
        ),
    )

    return (
        sigaa,
        preferences,
        rooms,
        original_allocations,
        scenario,
    )


def test_runner_maxsat_reports_optimum_without_fake_sat_metrics(
    tmp_path,
):
    (
        sigaa,
        preferences,
        rooms,
        original_allocations,
        scenario,
    ) = _inputs()

    result = run_allocation_experiment(
        sigaa=sigaa,
        preferences=preferences,
        rooms=rooms,
        original_allocations=original_allocations,
        scenario=scenario,
        algorithm="maxsat-rc2",
        output_dir=tmp_path,
    )

    assert result.status == "solved", result.error_message
    assert result.total_changes == 2
    assert result.room_changes == 2
    assert result.time_changes == 0
    assert result.professor_changes == 0
    assert result.maxsat_optimal_cost == 2
    assert result.runtime_seconds >= 0

    assert result.sat_solver_builds is None
    assert result.sat_solve_calls is None
    assert result.sat_oracle_seconds is None
    assert result.non_oracle_seconds is None

    output = (
        tmp_path
        / scenario.scenario_id
        / "maxsat-rc2"
    )

    assert (
        output / "solution_revised.csv"
    ).exists()

    assert (
        output / "solution_by_professor.csv"
    ).exists()

    assert (
        output / "changes.csv"
    ).exists()


def test_suite_compares_three_algorithms_and_writes_cost(
    tmp_path,
):
    (
        sigaa,
        preferences,
        rooms,
        original_allocations,
        scenario,
    ) = _inputs()

    algorithms = (
        "kernel-reiter",
        "partial-meet-reiter",
        "maxsat-rc2",
    )

    results = run_allocation_experiment_suite(
        sigaa=sigaa,
        preferences=preferences,
        rooms=rooms,
        original_allocations=original_allocations,
        scenarios=(scenario,),
        output_dir=tmp_path,
        algorithms=algorithms,
    )

    assert len(results) == 3

    assert tuple(
        result.algorithm for result in results
    ) == algorithms

    for result in results:
        assert result.status == "solved", result.error_message
        assert result.total_changes == 2
        assert result.perturbation_count == 1
        assert result.hamming_per_perturbation == 2.0

    assert results[0].maxsat_optimal_cost is None
    assert results[1].maxsat_optimal_cost is None
    assert results[2].maxsat_optimal_cost == 2

    assert results[0].sat_solve_calls is not None
    assert results[1].sat_solve_calls is not None

    summary = pd.read_csv(
        tmp_path / "summary.csv",
        sep=";",
        encoding="utf-8-sig",
    )

    assert len(summary) == 3
    assert "maxsat_optimal_cost" in summary.columns

    maxsat_row = summary.loc[
        summary["algorithm"] == "maxsat-rc2"
    ].iloc[0]

    assert maxsat_row["maxsat_optimal_cost"] == 2
    assert pd.isna(maxsat_row["sat_solve_calls"])
    assert pd.isna(maxsat_row["non_oracle_seconds"])

    other_rows = summary.loc[
        summary["algorithm"] != "maxsat-rc2"
    ]

    assert other_rows[
        "maxsat_optimal_cost"
    ].isna().all()


def test_runner_maxsat_reports_unsatisfiable_hard_constraints(
    tmp_path,
):
    (
        sigaa,
        preferences,
        rooms,
        original_allocations,
        scenario,
    ) = _inputs()

    only_original_room = rooms.iloc[:1].copy()

    result = run_allocation_experiment(
        sigaa=sigaa,
        preferences=preferences,
        rooms=only_original_room,
        original_allocations=original_allocations,
        scenario=scenario,
        algorithm="maxsat-rc2",
        output_dir=tmp_path,
    )

    assert result.status == "error"
    assert result.maxsat_optimal_cost is None
    assert result.total_changes is None
    assert "UnrevisableBeliefBaseError" in result.error_message
    assert result.sat_solve_calls is None
