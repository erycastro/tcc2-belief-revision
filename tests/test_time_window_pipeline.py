
"""Testa a janela temporal integrada aos tres operadores."""

import pandas as pd
import pytest

from timetable_revision.application.allocation_revision_pipeline import (
    run_allocation_decision_maxsat_revision,
    run_allocation_decision_reiter_kernel_revision,
    run_allocation_decision_reiter_partial_meet_revision,
)
from timetable_revision.domain.allocation_perturbations import (
    InvalidTime,
)
from timetable_revision.domain.sigaa import Meeting


OPERATORS = (
    (
        "kernel-reiter",
        run_allocation_decision_reiter_kernel_revision,
    ),
    (
        "partial-meet-reiter",
        run_allocation_decision_reiter_partial_meet_revision,
    ),
    (
        "maxsat-rc2",
        run_allocation_decision_maxsat_revision,
    ),
)


def _inputs():
    sigaa = pd.DataFrame([
        {
            "disciplina": "QXD0176",
            "disciplina_nome": "APRENDIZADO DE MAQUINA",
            "turma": "01A",
            "docente": "RENAN",
            "horarios": "QUI 10:00-12:00",
            "matriculados": 30,
            "capacidade": 40,
        }
    ])

    preferences = pd.DataFrame([
        {
            "disciplina": "QXD0176",
            "docente": "RENAN",
            "prioridade": 1,
        }
    ])

    rooms = pd.DataFrame([
        {"sala": "SALA A", "capacidade": 40},
        {"sala": "SALA B", "capacidade": 40},
    ])

    allocations = pd.DataFrame([
        {
            "disciplina": "QXD0176",
            "disciplina_nome": "APRENDIZADO DE MAQUINA",
            "turma": "01A",
            "meeting_index": 0,
            "horario": "QUI 10:00-12:00",
            "docente_atual": "RENAN",
            "sala": "SALA A",
            "matriculados": 30,
            "capacidade": 40,
        }
    ])

    return sigaa, preferences, rooms, allocations


@pytest.mark.parametrize(
    "algorithm, operator",
    OPERATORS,
)
def test_invalid_time_is_reallocated_within_120_minutes(
    algorithm,
    operator,
):
    sigaa, preferences, rooms, allocations = _inputs()

    perturbation = InvalidTime(
        course_code="QXD0176",
        section_code="01A",
        meeting=Meeting(
            day="QUI",
            start_time="10:00",
            end_time="12:00",
        ),
    )

    result = operator(
        sigaa=sigaa,
        preferences=preferences,
        rooms=rooms,
        original_allocations=allocations,
        perturbations=(perturbation,),
        max_shift_minutes=120,
    )

    assert len(result.revised_allocations) == 1

    revised = result.revised_allocations.iloc[0]

    # Dentro da janela, existe apenas uma alternativa
    # quando o horario original foi invalidado.
    assert revised["horario"] == "QUI 08:00-10:00"

    assert revised["docente"] == "RENAN"
    assert revised["sala"] == "SALA A"

    assert result.hamming_distance.total == 1
    assert result.hamming_distance.time_changes == 1
    assert result.hamming_distance.room_changes == 0
    assert result.hamming_distance.professor_changes == 0

    if algorithm == "maxsat-rc2":
        assert result.maxsat_optimal_cost == 1
    else:
        assert result.maxsat_optimal_cost is None


@pytest.mark.parametrize(
    "algorithm, operator",
    OPERATORS,
)
def test_zero_window_preserves_original_without_perturbations(
    algorithm,
    operator,
):
    sigaa, preferences, rooms, allocations = _inputs()

    result = operator(
        sigaa=sigaa,
        preferences=preferences,
        rooms=rooms,
        original_allocations=allocations,
        perturbations=(),
        max_shift_minutes=0,
    )

    revised = result.revised_allocations.iloc[0]

    assert revised["horario"] == "QUI 10:00-12:00"
    assert revised["sala"] == "SALA A"
    assert revised["docente"] == "RENAN"

    assert result.hamming_distance.total == 0

    if algorithm == "maxsat-rc2":
        assert result.maxsat_optimal_cost == 0
    else:
        assert result.maxsat_optimal_cost is None
