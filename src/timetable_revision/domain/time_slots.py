from timetable_revision.domain.sigaa import Meeting


WEEKDAYS = (
    "SEG",
    "TER",
    "QUA",
    "QUI",
    "SEX",
)


TIME_RANGES = (
    ("08:00", "10:00"),
    ("10:00", "12:00"),
    ("13:30", "15:30"),
    ("15:30", "17:30"),
    ("18:00", "20:00"),
)


EXPERIMENTAL_TIME_SLOTS = tuple(
    Meeting(
        day=day,
        start_time=start_time,
        end_time=end_time,
    )
    for day in WEEKDAYS
    for start_time, end_time
    in TIME_RANGES
)


def meeting_to_string(
    meeting: Meeting,
) -> str:
    return (
        f"{meeting.day} "
        f"{meeting.start_time}-"
        f"{meeting.end_time}"
    )