from timetable_revision.comparison.solution_diff import compare_solutions
from timetable_revision.domain.models import Assignment
from timetable_revision.domain.solution import TimetableSolution


def test_returns_no_changes_for_equal_solutions():
    solution = TimetableSolution(
        assignments=(
            Assignment("IA", "SEG_08", "S101"),
            Assignment("GRAFOS", "SEG_10", "S102"),
        )
    )

    changes = compare_solutions(solution, solution)

    assert changes == ()


def test_detects_timeslot_change():
    original = TimetableSolution(
        assignments=(
            Assignment("IA", "SEG_08", "S101"),
        )
    )

    revised = TimetableSolution(
        assignments=(
            Assignment("IA", "SEG_10", "S101"),
        )
    )

    changes = compare_solutions(original, revised)

    assert len(changes) == 1

    change = changes[0]

    assert change.course_id == "IA"
    assert change.old_timeslot_id == "SEG_08"
    assert change.new_timeslot_id == "SEG_10"
    assert change.old_room_id == "S101"
    assert change.new_room_id == "S101"


def test_detects_room_change():
    original = TimetableSolution(
        assignments=(
            Assignment("IA", "SEG_08", "S101"),
        )
    )

    revised = TimetableSolution(
        assignments=(
            Assignment("IA", "SEG_08", "S102"),
        )
    )

    changes = compare_solutions(original, revised)

    assert len(changes) == 1

    change = changes[0]

    assert change.old_room_id == "S101"
    assert change.new_room_id == "S102"


def test_returns_only_courses_that_changed():
    original = TimetableSolution(
        assignments=(
            Assignment("IA", "SEG_08", "S101"),
            Assignment("GRAFOS", "SEG_10", "S102"),
        )
    )

    revised = TimetableSolution(
        assignments=(
            Assignment("IA", "TER_08", "S101"),
            Assignment("GRAFOS", "SEG_10", "S102"),
        )
    )

    changes = compare_solutions(original, revised)

    assert len(changes) == 1
    assert changes[0].course_id == "IA"