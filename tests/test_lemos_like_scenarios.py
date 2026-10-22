import pandas as pd

from timetable_revision.domain.allocation_perturbations import (
    InvalidRoom,
    InvalidTime,
)
from timetable_revision.experiments.allocation_scenarios import (
    generate_lemos_like_scenarios,
    write_lemos_like_scenarios_csv,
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
        ]
    )


def test_generates_time_and_room_disruption_scenarios():
    scenarios = (
        generate_lemos_like_scenarios(
            allocations=(
                _build_allocations()
            ),
            scenario_count=2,
            seed=2026,
            invalid_time_probability=1.0,
            invalid_room_probability=1.0,
        )
    )

    assert len(scenarios) == 4

    time_scenarios = [
        scenario
        for scenario in scenarios
        if (
            scenario.disruption_type
            == "invalid_time"
        )
    ]

    room_scenarios = [
        scenario
        for scenario in scenarios
        if (
            scenario.disruption_type
            == "invalid_room"
        )
    ]

    assert len(
        time_scenarios
    ) == 2

    assert len(
        room_scenarios
    ) == 2

    for scenario in time_scenarios:
        assert len(
            scenario.perturbations
        ) == 3

        assert all(
            isinstance(
                perturbation,
                InvalidTime,
            )
            for perturbation
            in scenario.perturbations
        )

    for scenario in room_scenarios:
        assert len(
            scenario.perturbations
        ) == 3

        assert all(
            isinstance(
                perturbation,
                InvalidRoom,
            )
            for perturbation
            in scenario.perturbations
        )


def test_lemos_like_generation_is_reproducible():
    first = (
        generate_lemos_like_scenarios(
            allocations=(
                _build_allocations()
            ),
            scenario_count=5,
            seed=42,
        )
    )

    second = (
        generate_lemos_like_scenarios(
            allocations=(
                _build_allocations()
            ),
            scenario_count=5,
            seed=42,
        )
    )

    assert first == second


def test_writes_all_perturbations_of_scenarios(
    tmp_path,
):
    scenarios = (
        generate_lemos_like_scenarios(
            allocations=(
                _build_allocations()
            ),
            scenario_count=1,
            seed=42,
            invalid_time_probability=1.0,
            invalid_room_probability=1.0,
        )
    )

    path = (
        tmp_path
        / "lemos_scenarios.csv"
    )

    write_lemos_like_scenarios_csv(
        scenarios,
        path,
    )

    result = pd.read_csv(
        path,
        sep=";",
        encoding="utf-8-sig",
    )

    assert len(result) == 6

    assert set(
        result["disruption_type"]
    ) == {
        "invalid_time",
        "invalid_room",
    }

    assert set(
        result["scenario_id"]
    ) == {
        "invalid-time-001",
        "invalid-room-001",
    }