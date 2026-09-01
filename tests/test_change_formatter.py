from timetable_revision.domain.changes import AssignmentChange
from timetable_revision.presentation.change_formatter import (
    format_changes,
)


def test_formats_change_using_domain_names(small_instance):
    changes = (
        AssignmentChange(
            course_id="IA",
            old_timeslot_id="SEG_08",
            old_room_id="S101",
            new_timeslot_id="SEG_10",
            new_room_id="S101",
        ),
    )

    report = format_changes(
        changes,
        small_instance,
    )

    assert "Inteligência Artificial" in report
    assert "Paulo" in report
    assert "Segunda-feira" in report
    assert "08:00" in report
    assert "10:00" in report
    assert "S101" in report


def test_reports_number_of_changes(small_instance):
    changes = (
        AssignmentChange(
            course_id="IA",
            old_timeslot_id="SEG_08",
            old_room_id="S101",
            new_timeslot_id="SEG_10",
            new_room_id="S101",
        ),
    )

    report = format_changes(
        changes,
        small_instance,
    )

    assert "Alterações realizadas: 1" in report


def test_reports_when_no_change_is_needed(small_instance):
    report = format_changes(
        (),
        small_instance,
    )

    assert report == "Nenhuma alteração foi necessária."