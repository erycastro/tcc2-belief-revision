from pathlib import Path

from timetable_revision.application.sigaa_revision_pipeline import (
    run_sigaa_kernel_revision,
    run_sigaa_partial_meet_revision,
)
from timetable_revision.domain.sigaa import (
    Meeting,
)
from timetable_revision.domain.sigaa_perturbations import (
    SectionTimeUnavailable,
)
from timetable_revision.io.sigaa_csv_loader import (
    load_sigaa_input,
)


DATA_FILE = Path("data/sigaa/turmas.csv")


def _create_perturbation():
    return SectionTimeUnavailable(
        course_code="QXD0176",
        section_code="01A",
        meeting=Meeting(
            day="QUI",
            start_time="10:00",
            end_time="12:00",
        ),
    )


def test_runs_complete_sigaa_kernel_revision():
    sigaa_input = load_sigaa_input(
        DATA_FILE
    )

    perturbation = _create_perturbation()

    result = run_sigaa_kernel_revision(
        sigaa_input,
        (perturbation,),
    )

    revised = result.revised_input

    assert len(revised.sections) == 3

    section = revised.sections[0]

    assert len(section.meetings) == 2

    assert perturbation.meeting not in (
        section.meetings
    )

def test_runs_complete_sigaa_partial_meet_revision():
    sigaa_input = load_sigaa_input(
        DATA_FILE
    )

    perturbation = _create_perturbation()

    result = run_sigaa_partial_meet_revision(
        sigaa_input,
        (perturbation,),
    )

    revised = result.revised_input

    assert len(revised.sections) == 3

    section = revised.sections[0]

    assert len(section.meetings) == 2

    assert perturbation.meeting not in (
        section.meetings
    )

    assert len(result.changes) == 1

    change = result.changes[0]

    assert change.course_code == "QXD0176"
    assert change.section_code == "01A"

    assert (
        perturbation.meeting
        in change.old_meetings
    )

    assert (
        perturbation.meeting
        not in change.new_meetings
    )