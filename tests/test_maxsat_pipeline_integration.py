
"""Testes de integracao do MaxSAT/RC2 com o pipeline SIGAA."""

import pandas as pd
import pytest

from timetable_revision.application.allocation_revision_pipeline import (
    run_allocation_decision_maxsat_revision,
    run_allocation_decision_reiter_kernel_revision,
    run_allocation_decision_reiter_partial_meet_revision,
)
from timetable_revision.domain.allocation_perturbations import InvalidRoom
from timetable_revision.revision.base import UnrevisableBeliefBaseError


def sigaa() -> pd.DataFrame:
    return pd.DataFrame([{
        "disciplina": "QXD0176",
        "disciplina_nome": "APRENDIZADO DE MAQUINA",
        "turma": "01A",
        "docente": "RENAN",
        "horarios": "QUI 10:00-12:00",
        "matriculados": 30,
        "capacidade": 40,
    }])


def preferences() -> pd.DataFrame:
    return pd.DataFrame([{
        "disciplina": "QXD0176",
        "docente": "RENAN",
        "prioridade": 1,
    }])


def original_allocations() -> pd.DataFrame:
    return pd.DataFrame([{
        "disciplina": "QXD0176",
        "disciplina_nome": "APRENDIZADO DE MAQUINA",
        "turma": "01A",
        "meeting_index": 0,
        "horario": "QUI 10:00-12:00",
        "docente_atual": "RENAN",
        "sala": "SALA A",
        "matriculados": 30,
        "capacidade": 40,
    }])


def rooms(n: int = 2) -> pd.DataFrame:
    return pd.DataFrame([
        {"sala": "SALA A", "capacidade": 40},
        *(
            [{"sala": "SALA B", "capacidade": 40}]
            if n == 2
            else []
        ),
    ])


def invalid_room() -> InvalidRoom:
    return InvalidRoom(
        course_code="QXD0176",
        section_code="01A",
        room="SALA A",
    )


def run(operator, perturbations, n_rooms=2):
    return operator(
        sigaa=sigaa(),
        preferences=preferences(),
        perturbations=perturbations,
        rooms=rooms(n_rooms),
        original_allocations=original_allocations(),
    )


def test_maxsat_preserva_a_grade_viavel():
    result = run(
        run_allocation_decision_maxsat_revision,
        (),
    )

    assert result.hamming_distance.total == 0
    assert result.maxsat_optimal_cost == 0
    assert result.revised_allocations.iloc[0]["sala"] == "SALA A"


def test_maxsat_minimiza_uma_perturbacao_de_sala():
    result = run(
        run_allocation_decision_maxsat_revision,
        (invalid_room(),),
    )

    assert result.maxsat_optimal_cost == 1
    assert result.hamming_distance.total == 1
    assert result.hamming_distance.room_changes == 1
    assert result.hamming_distance.time_changes == 0
    assert result.hamming_distance.professor_changes == 0
    assert result.revised_allocations.iloc[0]["sala"] == "SALA B"
    assert len(result.changes) == 1


def test_tres_operadores_mesma_hd_minima():
    operators = (
        run_allocation_decision_reiter_kernel_revision,
        run_allocation_decision_reiter_partial_meet_revision,
        run_allocation_decision_maxsat_revision,
    )

    results = [
        run(operator, (invalid_room(),))
        for operator in operators
    ]

    assert [
        result.hamming_distance.total
        for result in results
    ] == [1, 1, 1]

    assert results[0].maxsat_optimal_cost is None
    assert results[1].maxsat_optimal_cost is None
    assert results[2].maxsat_optimal_cost == 1


def test_maxsat_falha_quando_restricoes_duras_sao_insatisfativeis():
    with pytest.raises(UnrevisableBeliefBaseError):
        run(
            run_allocation_decision_maxsat_revision,
            (invalid_room(),),
            n_rooms=1,
        )
