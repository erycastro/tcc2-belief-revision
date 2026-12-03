import pandas as pd

from timetable_revision.comparison.allocation_diff import (
    compare_allocation_sigaa,
)
from timetable_revision.presentation.allocation_change_formatter import (
    format_allocation_changes,
)


def _professor_changes():

    original = pd.DataFrame([
        {
            "disciplina": "QXD0176",
            "turma": "01A",
            "meeting_index": index,
            "horario": horario,
            "docente": "RENAN GOMES VIEIRA",
            "sala": "SALA A",
        }
        for index, horario in enumerate([
            "QUI 10:00-12:00",
            "SEX 10:00-12:00",
        ])
    ])

    revised = original.copy()

    revised["docente"] = "ATILIO GOMES LUIZ"

    return compare_allocation_sigaa(
        original,
        revised,
    )


def test_detects_professor_change():
    changes = _professor_changes()

    assert len(changes) == 1

    change = changes[0]

    assert change.course_code == "QXD0176"
    assert change.section_code == "01A"

    assert (
        change.old_professor
        == "RENAN GOMES VIEIRA"
    )

    assert (
        change.new_professor
        == "ATILIO GOMES LUIZ"
    )


def test_formats_professor_change():
    changes = _professor_changes()

    report = format_allocation_changes(
        changes
    )

    assert "QXD0176" in report
    assert "Turma 01A" in report

    assert (
        "RENAN GOMES VIEIRA"
        in report
    )

    assert (
        "ATILIO GOMES LUIZ"
        in report
    )

    assert "QUI 10:00-12:00" in report
    assert "SEX 10:00-12:00" in report


def test_compare_room_aware_allocation_detects_room_change():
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

    changes = compare_allocation_sigaa(
        original,
        revised,
    )

    assert len(changes) == 1

    change = changes[0]

    assert change.course_code == "QXD0176"
    assert change.section_code == "01A"

    assert change.old_professor == "RENAN"
    assert change.new_professor == "RENAN"

    assert len(change.meeting_changes) == 1

    meeting_change = (
        change.meeting_changes[0]
    )

    assert meeting_change.meeting_index == 0
    assert meeting_change.old_room == "SALA A"
    assert meeting_change.new_room == "SALA C"

    assert (
        meeting_change.old_schedule
        == "QUI 10:00-12:00"
    )

    assert (
        meeting_change.new_schedule
        == "QUI 10:00-12:00"
    )
