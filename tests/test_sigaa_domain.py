from dataclasses import FrozenInstanceError

import pytest

from timetable_revision.domain.sigaa import Meeting


def test_meeting_represents_time_slot():
    meeting = Meeting(
        day="SEG",
        start_time="08:00",
        end_time="10:00",
    )

    assert meeting.day == "SEG"
    assert meeting.start_time == "08:00"
    assert meeting.end_time == "10:00"


def test_meeting_is_immutable_and_hashable():
    meeting = Meeting("SEG", "08:00", "10:00")
    equivalent = Meeting("SEG", "08:00", "10:00")

    assert meeting == equivalent
    assert hash(meeting) == hash(equivalent)
    assert len({meeting, equivalent}) == 1

    with pytest.raises(FrozenInstanceError):
        meeting.day = "TER"
