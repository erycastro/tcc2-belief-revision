import pandas as pd
import pytest

from timetable_revision.experiments.scenario_generator import (
    generate_invalid_time_scenario,
)


def _allocations() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "horario": (
                    "QUI 10:00-12:00"
                ),
            },
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "horario": (
                    "SEX 10:00-12:00"
                ),
            },
            {
                "disciplina": "QXD0010",
                "turma": "01A",
                "horario": (
                    "SEG 08:00-10:00"
                ),
            },
        ]
    )


def test_same_seed_generates_same_scenario():
    first = (
        generate_invalid_time_scenario(
            _allocations(),
            perturbation_count=2,
            seed=42,
        )
    )

    second = (
        generate_invalid_time_scenario(
            _allocations(),
            perturbation_count=2,
            seed=42,
        )
    )

    assert first == second


def test_requested_number_of_perturbations_is_generated():
    scenario = (
        generate_invalid_time_scenario(
            _allocations(),
            perturbation_count=2,
            seed=10,
        )
    )

    assert len(scenario) == 2


def test_generated_perturbations_are_distinct():
    scenario = (
        generate_invalid_time_scenario(
            _allocations(),
            perturbation_count=3,
            seed=7,
        )
    )

    assert len(
        set(scenario)
    ) == 3


def test_generated_invalid_times_come_from_original_solution():
    allocations = _allocations()

    original = {
        (
            row.disciplina,
            row.turma,
            row.horario,
        )
        for row in allocations.itertuples(
            index=False
        )
    }

    scenario = (
        generate_invalid_time_scenario(
            allocations,
            perturbation_count=3,
            seed=5,
        )
    )

    generated = {
        (
            perturbation.course_code,
            perturbation.section_code,
            (
                f"{perturbation.meeting.day} "
                f"{perturbation.meeting.start_time}-"
                f"{perturbation.meeting.end_time}"
            ),
        )
        for perturbation in scenario
    }

    assert generated <= original


def test_rejects_zero_perturbations():
    with pytest.raises(
        ValueError,
        match="maior ou igual a 1",
    ):
        generate_invalid_time_scenario(
            _allocations(),
            perturbation_count=0,
            seed=1,
        )


def test_rejects_more_perturbations_than_available():
    with pytest.raises(
        ValueError,
        match="maior",
    ):
        generate_invalid_time_scenario(
            _allocations(),
            perturbation_count=4,
            seed=1,
        )