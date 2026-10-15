from pathlib import Path

from timetable_revision.application.revision_pipeline import (
    run_kernel_revision,
)
from timetable_revision.io.csv_loader import load_scenario
from timetable_revision.application.revision_pipeline import (
    run_kernel_revision,
    run_partial_meet_revision,
)


DATA_DIR = Path("data/synthetic")


def test_runs_complete_kernel_revision_from_csv():
    scenario = load_scenario(DATA_DIR)

    result = run_kernel_revision(scenario)

    assert len(result.changes) == 1
    assert len(result.revised_solution.assignments) == 3

    change = result.changes[0]

    assert change.course_id == "IA"

    assert change.old_timeslot_id == "SEG_08"
    assert change.old_room_id == "S101"

    assert (
        change.new_timeslot_id != "SEG_08"
        or change.new_room_id != "S101"
    )

def test_runs_complete_partial_meet_revision_from_csv():
    scenario = load_scenario(DATA_DIR)

    result = run_partial_meet_revision(
        scenario
    )

    assert len(
        result.revised_solution.assignments
    ) == 3

    assert len(result.changes) == 1