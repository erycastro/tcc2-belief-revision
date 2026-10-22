import pandas as pd

from timetable_revision.domain.allocation_perturbations import (
    InvalidRoom,
)
from timetable_revision.experiments.allocation_chain_search import (
    find_chain_scenarios,
)
from timetable_revision.experiments.allocation_scenarios import (
    AllocationDecisionScenario,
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


def _build_scenario():
    return AllocationDecisionScenario(
        scenario_id=(
            "invalid-room-chain-001"
        ),
        seed=42,
        perturbation=InvalidRoom(
            course_code="QXD0176",
            section_code="01A",
            room="SALA A",
        ),
    )


def test_kernel_finds_room_chain():
    results = find_chain_scenarios(
        sigaa=_build_sigaa(),
        preferences=_build_preferences(),
        rooms=_build_rooms(),
        original_allocations=(
            _build_original_allocations()
        ),
        scenarios=(
            _build_scenario(),
        ),
        algorithm="kernel-reiter",
    )

    assert len(results) == 1

    result = results[0]

    assert (
        result.scenario_id
        == "invalid-room-chain-001"
    )

    assert (
        result.algorithm
        == "kernel-reiter"
    )

    assert (
        result.perturbation_type
        == "invalid_room"
    )

    assert result.total_changes == 2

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


def test_partial_meet_finds_room_chain():
    results = find_chain_scenarios(
        sigaa=_build_sigaa(),
        preferences=_build_preferences(),
        rooms=_build_rooms(),
        original_allocations=(
            _build_original_allocations()
        ),
        scenarios=(
            _build_scenario(),
        ),
        algorithm=(
            "partial-meet-reiter"
        ),
    )

    assert len(results) == 1

    result = results[0]

    assert (
        result.algorithm
        == "partial-meet-reiter"
    )

    assert result.total_changes == 2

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