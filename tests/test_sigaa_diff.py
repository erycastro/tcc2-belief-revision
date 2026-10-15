from pathlib import Path

from timetable_revision.comparison.sigaa_diff import (
    compare_sigaa_inputs,
)
from timetable_revision.domain.sigaa import (
    CourseSection,
    Meeting,
    SigaaInput,
)
from timetable_revision.io.sigaa_csv_loader import (
    load_sigaa_input,
)


DATA_FILE = Path("data/sigaa/turmas.csv")


def test_returns_no_changes_for_equal_inputs():
    sigaa_input = load_sigaa_input(
        DATA_FILE
    )

    changes = compare_sigaa_inputs(
        sigaa_input,
        sigaa_input,
    )

    assert changes == ()


def test_detects_changed_section_schedule():
    original = load_sigaa_input(
        DATA_FILE
    )

    first = original.sections[0]

    changed_section = CourseSection(
        course_code=first.course_code,
        section_code=first.section_code,
        professor=first.professor,
        meetings=(
            Meeting(
                day="SEG",
                start_time="08:00",
                end_time="10:00",
            ),
            first.meetings[1],
        ),
        enrolled=first.enrolled,
        capacity=first.capacity,
    )

    revised = SigaaInput(
        sections=(
            changed_section,
            *original.sections[1:],
        )
    )

    changes = compare_sigaa_inputs(
        original,
        revised,
    )

    assert len(changes) == 1

    change = changes[0]

    assert change.course_code == "QXD0176"
    assert change.section_code == "01A"

    assert change.old_meetings == first.meetings
    assert change.new_meetings == changed_section.meetings