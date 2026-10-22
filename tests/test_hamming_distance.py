import pandas as pd
import pytest

from timetable_revision.comparison.hamming_distance import (
    semantic_hamming_distance,
)


def _solution(
    rows: list[dict],
) -> pd.DataFrame:
    return pd.DataFrame(rows)


def test_identical_solutions_have_zero_distance():
    original = _solution(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "docente": "RENAN",
                "horarios": (
                    "QUI 10:00-12:00|"
                    "SEX 10:00-12:00"
                ),
            }
        ]
    )

    result = semantic_hamming_distance(
        original,
        original.copy(),
    )

    assert result.professor_changes == 0
    assert result.time_changes == 0
    assert result.total == 0
    assert result.normalized == 0.0
    assert result.total_decisions == 3


def test_professor_change_counts_once_per_section():
    original = _solution(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "docente": "RENAN",
                "horarios": (
                    "QUI 10:00-12:00|"
                    "SEX 10:00-12:00"
                ),
            }
        ]
    )

    revised = original.copy()
    revised.loc[
        0,
        "docente",
    ] = "LIVIA"

    result = semantic_hamming_distance(
        original,
        revised,
    )

    assert result.professor_changes == 1
    assert result.time_changes == 0

    # Importante:
    # mesmo com dois encontros, trocar o
    # professor da turma custa apenas 1.
    assert result.total == 1

    # 1 professor + 2 encontros = 3 decisões.
    assert result.normalized == pytest.approx(
        1 / 3
    )


def test_one_changed_meeting_counts_one():
    original = _solution(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "docente": "RENAN",
                "horarios": (
                    "QUI 10:00-12:00|"
                    "SEX 10:00-12:00"
                ),
            }
        ]
    )

    revised = _solution(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "docente": "RENAN",
                "horarios": (
                    "QUI 10:00-12:00|"
                    "SEX 14:00-16:00"
                ),
            }
        ]
    )

    result = semantic_hamming_distance(
        original,
        revised,
    )

    assert result.professor_changes == 0
    assert result.time_changes == 1
    assert result.total == 1


def test_professor_and_time_changes_are_added():
    original = _solution(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "docente": "RENAN",
                "horarios": (
                    "QUI 10:00-12:00|"
                    "SEX 10:00-12:00"
                ),
            }
        ]
    )

    revised = _solution(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "docente": "LIVIA",
                "horarios": (
                    "QUI 10:00-12:00|"
                    "SEX 14:00-16:00"
                ),
            }
        ]
    )

    result = semantic_hamming_distance(
        original,
        revised,
    )

    assert result.professor_changes == 1
    assert result.time_changes == 1
    assert result.total == 2
    assert result.normalized == pytest.approx(
        2 / 3
    )


def test_two_changed_meetings_count_two():
    original = _solution(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "docente": "RENAN",
                "horarios": (
                    "QUI 10:00-12:00|"
                    "SEX 10:00-12:00"
                ),
            }
        ]
    )

    revised = _solution(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "docente": "RENAN",
                "horarios": (
                    "SEG 08:00-10:00|"
                    "TER 08:00-10:00"
                ),
            }
        ]
    )

    result = semantic_hamming_distance(
        original,
        revised,
    )

    assert result.professor_changes == 0
    assert result.time_changes == 2
    assert result.total == 2


def test_meeting_order_does_not_change_distance():
    original = _solution(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "docente": "RENAN",
                "horarios": (
                    "QUI 10:00-12:00|"
                    "SEX 10:00-12:00"
                ),
            }
        ]
    )

    revised = _solution(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "docente": "RENAN",
                "horarios": (
                    "SEX 10:00-12:00|"
                    "QUI 10:00-12:00"
                ),
            }
        ]
    )

    result = semantic_hamming_distance(
        original,
        revised,
    )

    assert result.total == 0


def test_different_number_of_meetings_is_rejected():
    original = _solution(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "docente": "RENAN",
                "horarios": (
                    "QUI 10:00-12:00|"
                    "SEX 10:00-12:00"
                ),
            }
        ]
    )

    revised = _solution(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "docente": "RENAN",
                "horarios": (
                    "QUI 10:00-12:00"
                ),
            }
        ]
    )

    with pytest.raises(
        ValueError,
        match="quantidade de encontros",
    ):
        semantic_hamming_distance(
            original,
            revised,
        )

def test_hamming_distance_counts_room_changes():
    original = pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "meeting_index": 0,
                "horario": "QUI 10:00-12:00",
                "docente": "RENAN",
                "sala": "SALA A",
            },
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "meeting_index": 1,
                "horario": "SEX 10:00-12:00",
                "docente": "RENAN",
                "sala": "SALA B",
            },
        ]
    )

    revised = pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "meeting_index": 0,
                "horario": "QUI 10:00-12:00",
                "docente": "RENAN",
                "sala": "SALA C",
            },
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "meeting_index": 1,
                "horario": "SEX 10:00-12:00",
                "docente": "RENAN",
                "sala": "SALA B",
            },
        ]
    )

    result = semantic_hamming_distance(
        original,
        revised,
    )

    assert result.professor_changes == 0
    assert result.time_changes == 0
    assert result.room_changes == 1

    assert result.total == 1

    # 1 professor
    # + 2 horários
    # + 2 salas
    assert result.total_decisions == 5

    assert result.normalized == 0.2