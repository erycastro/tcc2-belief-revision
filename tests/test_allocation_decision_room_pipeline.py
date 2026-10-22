import pandas as pd

from timetable_revision.application.allocation_revision_pipeline import (
    run_allocation_decision_reiter_kernel_revision,
    run_allocation_decision_reiter_partial_meet_revision,
)
from timetable_revision.domain.allocation_perturbations import (
    InvalidRoom,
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
                "horarios":
                    "QUI 10:00-12:00",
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


def _build_invalid_room():
    return InvalidRoom(
        course_code="QXD0176",
        section_code="01A",
        room="SALA A",
    )


def _assert_room_only_revision(
    result,
):
    assert len(
        result.revised_allocations
    ) == 1

    revised = (
        result.revised_allocations.iloc[0]
    )

    assert (
        revised["disciplina"]
        == "QXD0176"
    )

    assert (
        revised["disciplina_nome"]
        == "APRENDIZADO DE MÁQUINA"
    )

    assert revised["turma"] == "01A"

    assert (
        revised["meeting_index"]
        == 0
    )

    assert (
        revised["docente"]
        == "RENAN"
    )

    assert (
        revised["horario"]
        == "QUI 10:00-12:00"
    )

    assert (
        revised["sala"]
        == "SALA B"
    )

    assert (
        result.hamming_distance
        .professor_changes
        == 0
    )

    assert (
        result.hamming_distance
        .time_changes
        == 0
    )

    assert (
        result.hamming_distance
        .room_changes
        == 1
    )

    assert (
        result.hamming_distance.total
        == 1
    )

    assert len(result.changes) == 1

    change = result.changes[0]

    assert (
        change.course_code
        == "QXD0176"
    )

    assert (
        change.course_name
        == "APRENDIZADO DE MÁQUINA"
    )

    assert (
        change.section_code
        == "01A"
    )

    assert (
        change.old_professor
        == "RENAN"
    )

    assert (
        change.new_professor
        == "RENAN"
    )

    assert len(
        change.meeting_changes
    ) == 1

    meeting_change = (
        change.meeting_changes[0]
    )

    assert (
        meeting_change.meeting_index
        == 0
    )

    assert (
        meeting_change.old_schedule
        == "QUI 10:00-12:00"
    )

    assert (
        meeting_change.new_schedule
        == "QUI 10:00-12:00"
    )

    assert (
        meeting_change.old_room
        == "SALA A"
    )

    assert (
        meeting_change.new_room
        == "SALA B"
    )


def test_room_aware_pipeline_preserves_original_solution():
    result = (
        run_allocation_decision_reiter_kernel_revision(
            sigaa=_build_sigaa(),
            preferences=_build_preferences(),
            perturbations=(),
            rooms=_build_rooms(),
            original_allocations=(
                _build_original_allocations()
            ),
        )
    )

    assert len(
        result.revised_allocations
    ) == 1

    revised = (
        result.revised_allocations.iloc[0]
    )

    assert (
        revised["disciplina"]
        == "QXD0176"
    )

    assert (
        revised["disciplina_nome"]
        == "APRENDIZADO DE MÁQUINA"
    )

    assert revised["turma"] == "01A"

    assert (
        revised["meeting_index"]
        == 0
    )

    assert (
        revised["docente"]
        == "RENAN"
    )

    assert (
        revised["horario"]
        == "QUI 10:00-12:00"
    )

    assert (
        revised["sala"]
        == "SALA A"
    )

    assert (
        result.hamming_distance.total
        == 0
    )

    assert (
        result.hamming_distance
        .professor_changes
        == 0
    )

    assert (
        result.hamming_distance
        .time_changes
        == 0
    )

    assert (
        result.hamming_distance
        .room_changes
        == 0
    )

    assert result.changes == ()


def test_reiter_kernel_handles_invalid_room():
    result = (
        run_allocation_decision_reiter_kernel_revision(
            sigaa=_build_sigaa(),
            preferences=_build_preferences(),
            perturbations=(
                _build_invalid_room(),
            ),
            rooms=_build_rooms(),
            original_allocations=(
                _build_original_allocations()
            ),
        )
    )

    _assert_room_only_revision(
        result
    )


def test_reiter_partial_meet_handles_invalid_room():
    result = (
        run_allocation_decision_reiter_partial_meet_revision(
            sigaa=_build_sigaa(),
            preferences=_build_preferences(),
            perturbations=(
                _build_invalid_room(),
            ),
            rooms=_build_rooms(),
            original_allocations=(
                _build_original_allocations()
            ),
        )
    )

    _assert_room_only_revision(
        result
    )