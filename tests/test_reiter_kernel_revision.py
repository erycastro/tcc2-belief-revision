import pandas as pd

from timetable_revision.application.allocation_revision_pipeline import (
    run_allocation_decision_revision,
    run_allocation_decision_reiter_kernel_revision,
)
from timetable_revision.domain.allocation_perturbations import (
    InvalidRoom,
)
from tests.support.exact_revision import ExactKernelRevision
from timetable_revision.sat.pysat_oracle import (
    PySATOracle,
)


def _inputs():

    sigaa = pd.DataFrame([
        {
            "disciplina": "QXD0001",
            "turma": "01A",
            "docente": "PROFESSOR A",
            "horarios": "SEG 08:00-10:00",
            "matriculados": 30,
            "capacidade": 40,
        }
    ])

    preferences = pd.DataFrame([
        {
            "disciplina": "QXD0001",
            "docente": "PROFESSOR A",
            "prioridade": 1,
        }
    ])

    allocations = pd.DataFrame([
        {
            "disciplina": "QXD0001",
            "turma": "01A",
            "meeting_index": 0,
            "horario": "SEG 08:00-10:00",
            "docente_atual": "PROFESSOR A",
            "sala": "SALA A",
            "matriculados": 30,
            "capacidade": 40,
        }
    ])

    rooms = pd.DataFrame([
        {"sala": "SALA A", "capacidade": 40},
        {"sala": "SALA B", "capacidade": 40},
    ])

    return {
        "sigaa": sigaa,
        "preferences": preferences,
        "original_allocations": allocations,
        "rooms": rooms,
    }


def test_reiter_matches_exact_kernel():

    perturbations = (
        InvalidRoom(
            course_code="QXD0001",
            section_code="01A",
            room="SALA A",
        ),
    )

    inputs = _inputs()

    exact = run_allocation_decision_revision(
        **inputs,
        perturbations=perturbations,
        operator=ExactKernelRevision(
            PySATOracle()
        ),
    )

    reiter = (
        run_allocation_decision_reiter_kernel_revision(
            **inputs,
            perturbations=perturbations,
        )
    )

    assert exact.hamming_distance.total == 1
    assert reiter.hamming_distance.total == 1

    for result in (exact, reiter):

        hd = result.hamming_distance

        assert hd.professor_changes == 0
        assert hd.time_changes == 0
        assert hd.room_changes == 1

        assert (
            result.revised_allocations.iloc[0]["sala"]
            == "SALA B"
        )


def test_reiter_preserves_everything_without_perturbation():

    result = run_allocation_decision_reiter_kernel_revision(
        **_inputs(),
        perturbations=(),
    )

    assert result.hamming_distance.total == 0
    assert result.changes == ()

    row = result.revised_allocations.iloc[0]

    assert row["docente"] == "PROFESSOR A"
    assert row["horario"] == "SEG 08:00-10:00"
    assert row["sala"] == "SALA A"
