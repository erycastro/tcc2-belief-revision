import pandas as pd
import pytest

from timetable_revision.application.allocation_revision_pipeline import (
    run_allocation_decision_reiter_kernel_revision,
    run_allocation_decision_reiter_partial_meet_revision,
)
from timetable_revision.domain.allocation_perturbations import (
    InvalidTime,
    ProfessorUnavailable,
)
from timetable_revision.domain.sigaa import (
    Meeting,
)


def _sigaa() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "docente": "RENAN",
                "horarios": (
                    "QUI 10:00-12:00"
                    "|SEX 10:00-12:00"
                ),
                "matriculados": 33,
                "capacidade": 40,
            },
        ]
    )


def _preferences() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "docente": "RENAN",
                "disciplina": "QXD0176",
                "prioridade": 1,
            },
            {
                "docente": "LIVIA",
                "disciplina": "QXD0176",
                "prioridade": 2,
            },
        ]
    )


def _perturbations():
    return (
        InvalidTime(
            course_code="QXD0176",
            section_code="01A",
            meeting=Meeting(
                day="QUI",
                start_time="10:00",
                end_time="12:00",
            ),
        ),
    )


@pytest.mark.parametrize(
    "revision_function",
    [
        run_allocation_decision_reiter_kernel_revision,
        run_allocation_decision_reiter_partial_meet_revision,
    ],
)
def test_invalid_time_changes_only_one_time(
    revision_function,
):
    result = revision_function(
        _sigaa(),
        _preferences(),
        _perturbations(),
    )

    revised = result.revised_sigaa.iloc[0]

    # Não há motivo para trocar o professor.
    assert revised["docente"] == "RENAN"

    revised_times = set(
        revised["horarios"].split("|")
    )

    # O horário invalidado precisa desaparecer.
    assert (
        "QUI 10:00-12:00"
        not in revised_times
    )

    # O outro encontro original deve ser preservado.
    assert (
        "SEX 10:00-12:00"
        in revised_times
    )

    # A turma continua possuindo dois encontros.
    assert len(revised_times) == 2

    hd = result.hamming_distance

    assert hd.professor_changes == 0
    assert hd.time_changes == 1
    assert hd.total == 1
    assert hd.total_decisions == 3
    assert hd.normalized == pytest.approx(
        1 / 3
    )

def test_without_perturbation_preserves_original_solution():
    result = (
        run_allocation_decision_reiter_kernel_revision(
            _sigaa(),
            _preferences(),
            (),
        )
    )

    hd = result.hamming_distance

    assert hd.professor_changes == 0
    assert hd.time_changes == 0
    assert hd.total == 0
    assert hd.normalized == 0.0

@pytest.mark.parametrize(
    "revision_function",
    [
        run_allocation_decision_reiter_kernel_revision,
        run_allocation_decision_reiter_partial_meet_revision,
    ],
)
def test_professor_unavailable_requires_one_semantic_change(
    revision_function,
):
    perturbations = (
        ProfessorUnavailable(
            professor="RENAN",
            meeting=Meeting(
                day="QUI",
                start_time="10:00",
                end_time="12:00",
            ),
        ),
    )

    result = revision_function(
        _sigaa(),
        _preferences(),
        perturbations,
    )

    revised = result.revised_sigaa.iloc[0]

    revised_times = set(
        revised["horarios"].split("|")
    )

    # A combinação original
    # RENAN + QUI 10-12
    # não pode continuar existindo.
    assert not (
        revised["docente"] == "RENAN"
        and "QUI 10:00-12:00"
        in revised_times
    )

    # O operador pode resolver de duas formas
    # igualmente mínimas:
    #
    # 1. trocar o professor
    # ou
    # 2. trocar esse horário.
    #
    # Em ambos os casos, uma única decisão
    # semântica precisa mudar.
    assert (
        result.hamming_distance.total
        == 1
    )