from pathlib import Path

from timetable_revision.domain.sigaa_beliefs import (
    SigaaBeliefBase,
)
from timetable_revision.io.sigaa_csv_loader import (
    load_sigaa_input,
)


DATA_FILE = Path("data/sigaa/turmas.csv")


def test_creates_belief_for_each_current_meeting():
    sigaa_input = load_sigaa_input(DATA_FILE)

    belief_base = SigaaBeliefBase.from_sigaa_input(
        sigaa_input
    )

    assert len(belief_base.beliefs) == 6


def test_belief_represents_current_section_meeting():
    sigaa_input = load_sigaa_input(DATA_FILE)

    belief_base = SigaaBeliefBase.from_sigaa_input(
        sigaa_input
    )

    belief = belief_base.beliefs[0]

    assert belief.course_code == "QXD0176"
    assert belief.section_code == "01A"

    assert belief.meeting.day == "QUI"
    assert belief.meeting.start_time == "10:00"
    assert belief.meeting.end_time == "12:00"


def test_belief_has_readable_unique_id():
    sigaa_input = load_sigaa_input(DATA_FILE)

    belief_base = SigaaBeliefBase.from_sigaa_input(
        sigaa_input
    )

    belief = belief_base.beliefs[0]

    assert belief.id == (
        "keep::QXD0176::01A"
        "::QUI::10:00::12:00"
    )

    ids = [
        belief.id
        for belief in belief_base.beliefs
    ]

    assert len(ids) == len(set(ids))