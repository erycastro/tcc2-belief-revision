import pandas as pd

from timetable_revision.domain.allocation_perturbations import (
    InvalidRoom,
    InvalidTime,
)
from timetable_revision.experiments.allocation_scenarios import (
    generate_allocation_scenarios,
    load_allocation_scenarios_csv,
    write_allocation_scenarios_csv,
)


def _build_allocations():
    return pd.DataFrame(
        [
            {
                "disciplina": "QXD0001",
                "turma": "01A",
                "meeting_index": 0,
                "horario":
                    "SEG 08:00-10:00",
                "sala": "SALA A",
            },
            {
                "disciplina": "QXD0001",
                "turma": "01A",
                "meeting_index": 1,
                "horario":
                    "QUA 08:00-10:00",
                "sala": "SALA B",
            },
            {
                "disciplina": "QXD0002",
                "turma": "01A",
                "meeting_index": 0,
                "horario":
                    "TER 10:00-12:00",
                "sala": "SALA C",
            },
            {
                "disciplina": "QXD0003",
                "turma": "02A",
                "meeting_index": 0,
                "horario":
                    "QUI 13:30-15:30",
                "sala": "SALA D",
            },
        ]
    )


def test_generates_requested_scenario_types():
    scenarios = (
        generate_allocation_scenarios(
            allocations=(
                _build_allocations()
            ),
            invalid_time_count=2,
            invalid_room_count=2,
            seed=42,
        )
    )

    assert len(scenarios) == 4

    invalid_times = [
        scenario
        for scenario in scenarios
        if isinstance(
            scenario.perturbation,
            InvalidTime,
        )
    ]

    invalid_rooms = [
        scenario
        for scenario in scenarios
        if isinstance(
            scenario.perturbation,
            InvalidRoom,
        )
    ]

    assert len(
        invalid_times
    ) == 2

    assert len(
        invalid_rooms
    ) == 2


def test_generation_is_reproducible():
    first = (
        generate_allocation_scenarios(
            allocations=(
                _build_allocations()
            ),
            invalid_time_count=2,
            invalid_room_count=2,
            seed=123,
        )
    )

    second = (
        generate_allocation_scenarios(
            allocations=(
                _build_allocations()
            ),
            invalid_time_count=2,
            invalid_room_count=2,
            seed=123,
        )
    )

    assert first == second


def test_scenarios_csv_round_trip(
    tmp_path,
):
    scenarios = (
        generate_allocation_scenarios(
            allocations=(
                _build_allocations()
            ),
            invalid_time_count=2,
            invalid_room_count=2,
            seed=99,
        )
    )

    path = (
        tmp_path
        / "scenarios.csv"
    )

    write_allocation_scenarios_csv(
        scenarios,
        path,
    )

    loaded = (
        load_allocation_scenarios_csv(
            path
        )
    )

    assert loaded == scenarios