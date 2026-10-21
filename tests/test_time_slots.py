from timetable_revision.domain.sigaa import (
    Meeting,
)
from timetable_revision.domain.time_slots import (
    EXPERIMENTAL_TIME_SLOTS,
    TIME_RANGES,
    WEEKDAYS,
    meeting_to_string,
)


def test_experimental_domain_has_25_slots():
    assert len(
        EXPERIMENTAL_TIME_SLOTS
    ) == 25


def test_experimental_slots_are_unique():
    assert len(
        set(EXPERIMENTAL_TIME_SLOTS)
    ) == 25


def test_domain_has_five_weekdays():
    days = {
        meeting.day
        for meeting
        in EXPERIMENTAL_TIME_SLOTS
    }

    assert days == set(WEEKDAYS)


def test_each_day_has_all_five_time_ranges():
    for day in WEEKDAYS:
        ranges = {
            (
                meeting.start_time,
                meeting.end_time,
            )
            for meeting
            in EXPERIMENTAL_TIME_SLOTS
            if meeting.day == day
        }

        assert ranges == set(
            TIME_RANGES
        )


def test_friday_evening_is_allowed():
    friday_evening = Meeting(
        day="SEX",
        start_time="18:00",
        end_time="20:00",
    )

    assert (
        friday_evening
        in EXPERIMENTAL_TIME_SLOTS
    )


def test_meeting_to_string():
    meeting = Meeting(
        day="SEX",
        start_time="18:00",
        end_time="20:00",
    )

    assert (
        meeting_to_string(meeting)
        == "SEX 18:00-20:00"
    )