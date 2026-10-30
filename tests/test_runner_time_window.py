
"""Verifica propagacao da janela temporal no runner e no summary CSV."""

import pandas as pd
import pytest

from timetable_revision.domain.allocation_perturbations import InvalidTime
from timetable_revision.domain.sigaa import Meeting
from timetable_revision.experiments.allocation_runner import (
    run_allocation_experiment,
    run_allocation_experiment_suite,
)
from timetable_revision.experiments.allocation_scenarios import (
    AllocationDisruptionScenario,
)


ALGORITHMS = (
    "kernel-reiter",
    "partial-meet-reiter",
    "maxsat-rc2",
)


def _data():
    sigaa = pd.DataFrame([{
        "disciplina": "QXD0176",
        "turma": "01A",
        "docente": "RENAN",
        "horarios": "QUI 10:00-12:00",
        "matriculados": 30,
        "capacidade": 40,
    }])

    preferences = pd.DataFrame([{
        "disciplina": "QXD0176",
        "docente": "RENAN",
        "prioridade": 1,
    }])

    rooms = pd.DataFrame([
        {"sala": "SALA A", "capacidade": 40},
        {"sala": "SALA B", "capacidade": 40},
    ])

    allocations = pd.DataFrame([{
        "disciplina": "QXD0176",
        "turma": "01A",
        "meeting_index": 0,
        "horario": "QUI 10:00-12:00",
        "docente_atual": "RENAN",
        "sala": "SALA A",
        "matriculados": 30,
        "capacidade": 40,
    }])

    scenario = AllocationDisruptionScenario(
        scenario_id="time-window-001",
        seed=2026,
        disruption_type="invalid_time",
        perturbations=(
            InvalidTime(
                course_code="QXD0176",
                section_code="01A",
                meeting=Meeting(
                    day="QUI",
                    start_time="10:00",
                    end_time="12:00",
                ),
            ),
        ),
    )

    return sigaa, preferences, rooms, allocations, scenario


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_runner_forwards_window_to_each_operator(algorithm, tmp_path):
    sigaa, preferences, rooms, allocations, scenario = _data()

    result = run_allocation_experiment(
        sigaa=sigaa,
        preferences=preferences,
        rooms=rooms,
        original_allocations=allocations,
        scenario=scenario,
        algorithm=algorithm,
        output_dir=tmp_path,
        max_shift_minutes=120,
    )

    assert result.status == "solved", result.error_message
    assert result.max_shift_minutes == 120
    assert result.total_changes == 1
    assert result.time_changes == 1
    assert result.room_changes == 0

    solution = pd.read_csv(
        tmp_path / scenario.scenario_id / algorithm / "solution_revised.csv",
        sep=";",
        encoding="utf-8-sig",
    )

    assert solution.iloc[0]["horario"] == "QUI 08:00-10:00"

    if algorithm == "maxsat-rc2":
        assert result.maxsat_optimal_cost == 1
    else:
        assert result.maxsat_optimal_cost is None


def test_suite_records_window_and_legacy_default_in_csv(tmp_path):
    sigaa, preferences, rooms, allocations, scenario = _data()

    base = dict(
        sigaa=sigaa,
        preferences=preferences,
        rooms=rooms,
        original_allocations=allocations,
        scenarios=(scenario,),
        algorithms=("maxsat-rc2",),
    )

    limited = run_allocation_experiment_suite(
        **base,
        output_dir=tmp_path / "limited",
        max_shift_minutes=120,
    )

    unlimited = run_allocation_experiment_suite(
        **base,
        output_dir=tmp_path / "unlimited",
    )

    assert limited[0].status == "solved", limited[0].error_message
    assert unlimited[0].status == "solved", unlimited[0].error_message
    assert limited[0].max_shift_minutes == 120
    assert unlimited[0].max_shift_minutes is None

    limited_csv = pd.read_csv(
        tmp_path / "limited" / "summary.csv",
        sep=";",
    )

    unlimited_csv = pd.read_csv(
        tmp_path / "unlimited" / "summary.csv",
        sep=";",
    )

    assert limited_csv.loc[0, "max_shift_minutes"] == 120
    assert pd.isna(unlimited_csv.loc[0, "max_shift_minutes"])


def test_invalid_window_is_rejected_before_creating_outputs(tmp_path):
    sigaa, preferences, rooms, allocations, scenario = _data()
    target = tmp_path / "invalid"

    with pytest.raises(ValueError, match="max_shift_minutes"):
        run_allocation_experiment_suite(
            sigaa=sigaa,
            preferences=preferences,
            rooms=rooms,
            original_allocations=allocations,
            scenarios=(scenario,),
            output_dir=target,
            algorithms=("maxsat-rc2",),
            max_shift_minutes=-1,
        )

    assert not target.exists()
