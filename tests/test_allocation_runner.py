import pandas as pd

from timetable_revision.domain.allocation_perturbations import (
    InvalidRoom,
    InvalidTime,
)
from timetable_revision.domain.sigaa import (
    Meeting,
)
from tests.support.allocation_runner import (
    run_allocation_experiment_suite,
)
from tests.support.allocation_runner import AllocationDecisionScenario
from timetable_revision.experiments.allocation_scenarios import (
    AllocationDisruptionScenario,
)


def _build_sigaa():
    return pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "disciplina_nome":
                    "APRENDIZADO DE MÁQUINA",
                "turma": "01A",
                "docente": "RENAN",
                "horarios": (
                    "QUI 10:00-12:00"
                    "|SEX 10:00-12:00"
                ),
                "matriculados": 30,
                "capacidade": 40,
            }
        ]
    )


def _build_preferences():
    return pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "docente": "RENAN",
                "prioridade": 1,
            }
        ]
    )


def _build_rooms():
    return pd.DataFrame(
        [
            {
                "sala": "SALA A",
                "capacidade": 40,
            },
            {
                "sala": "SALA B",
                "capacidade": 40,
            },
        ]
    )


def _build_original_allocations():
    return pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "disciplina_nome":
                    "APRENDIZADO DE MÁQUINA",
                "turma": "01A",
                "meeting_index": 0,
                "horario":
                    "QUI 10:00-12:00",
                "docente_atual": "RENAN",
                "sala": "SALA A",
                "matriculados": 30,
                "capacidade": 40,
            },
            {
                "disciplina": "QXD0176",
                "disciplina_nome":
                    "APRENDIZADO DE MÁQUINA",
                "turma": "01A",
                "meeting_index": 1,
                "horario":
                    "SEX 10:00-12:00",
                "docente_atual": "RENAN",
                "sala": "SALA A",
                "matriculados": 30,
                "capacidade": 40,
            },
        ]
    )


def _build_scenario():
    return AllocationDecisionScenario(
        scenario_id=(
            "invalid-room-001"
        ),
        seed=42,
        perturbation=InvalidRoom(
            course_code="QXD0176",
            section_code="01A",
            room="SALA A",
        ),
    )


def test_suite_runs_same_scenario_with_both_algorithms(
    tmp_path,
):
    results = (
        run_allocation_experiment_suite(
            sigaa=_build_sigaa(),
            preferences=_build_preferences(),
            rooms=_build_rooms(),
            original_allocations=(
                _build_original_allocations()
            ),
            scenarios=(
                _build_scenario(),
            ),
            output_dir=tmp_path,
        )
    )

    assert len(results) == 2

    algorithms = {
        result.algorithm
        for result in results
    }

    assert algorithms == {
        "kernel-reiter",
        "partial-meet-reiter",
    }

    for result in results:
        assert (
            result.scenario_id
            == "invalid-room-001"
        )

        assert (
            result.status
            == "solved"
        )

        assert (
            result.perturbation_count
            == 1
        )

        assert (
            result.total_changes
            == 2
        )

        assert (
            result.hamming_per_perturbation
            == 2.0
        )

        assert (
            result.professor_changes
            == 0
        )

        assert (
            result.time_changes
            == 0
        )

        assert (
            result.room_changes
            == 2
        )

        assert (
            result.changed_sections
            == 1
        )

        assert (
            result.runtime_seconds
            >= 0
        )


def test_suite_writes_results_and_summary(
    tmp_path,
):
    run_allocation_experiment_suite(
        sigaa=_build_sigaa(),
        preferences=_build_preferences(),
        rooms=_build_rooms(),
        original_allocations=(
            _build_original_allocations()
        ),
        scenarios=(
            _build_scenario(),
        ),
        output_dir=tmp_path,
    )

    summary_path = (
        tmp_path
        / "summary.csv"
    )

    assert (
        summary_path.exists()
    )

    summary = pd.read_csv(
        summary_path,
        sep=";",
        encoding="utf-8-sig",
    )

    assert len(summary) == 2

    assert set(
        summary["algorithm"]
    ) == {
        "kernel-reiter",
        "partial-meet-reiter",
    }

    assert set(
        summary["status"]
    ) == {
        "solved",
    }

    assert set(
        summary[
            "perturbation_count"
        ]
    ) == {
        1,
    }

    assert set(
        summary["total_changes"]
    ) == {
        2,
    }

    for algorithm in (
        "kernel-reiter",
        "partial-meet-reiter",
    ):
        directory = (
            tmp_path
            / "invalid-room-001"
            / algorithm
        )

        assert (
            directory
            / "solution_revised.csv"
        ).exists()

        assert (
            directory
            / "solution_by_professor.csv"
        ).exists()

        assert (
            directory
            / "changes.csv"
        ).exists()


def test_suite_accepts_multiple_perturbations_in_one_scenario(
    tmp_path,
):
    scenario = (
        AllocationDisruptionScenario(
            scenario_id=(
                "combined-disruption-001"
            ),
            seed=2026,
            disruption_type="mixed",
            perturbations=(
                InvalidRoom(
                    course_code=(
                        "QXD0176"
                    ),
                    section_code="01A",
                    room="SALA A",
                ),
                InvalidTime(
                    course_code=(
                        "QXD0176"
                    ),
                    section_code="01A",
                    meeting=Meeting(
                        day="QUI",
                        start_time="10:00",
                        end_time="12:00",
                    ),
                ),
            ),
        )
    )

    results = (
        run_allocation_experiment_suite(
            sigaa=_build_sigaa(),
            preferences=_build_preferences(),
            rooms=_build_rooms(),
            original_allocations=(
                _build_original_allocations()
            ),
            scenarios=(
                scenario,
            ),
            output_dir=tmp_path,
            algorithms=(
                "kernel-reiter",
            ),
        )
    )

    assert len(results) == 1

    result = results[0]

    assert (
        result.status
        == "solved"
    )

    assert (
        result.perturbation_count
        == 2
    )

    assert (
        result.total_changes
        == 3
    )

    assert (
        result.professor_changes
        == 0
    )

    assert (
        result.time_changes
        == 1
    )

    assert (
        result.room_changes
        == 2
    )

    assert (
        result.hamming_per_perturbation
        == 1.5
    )