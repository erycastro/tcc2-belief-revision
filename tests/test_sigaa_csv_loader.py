from pathlib import Path

from timetable_revision.io.sigaa_csv_loader import (
    load_sigaa_input,
)


DATA_FILE = Path("data/sigaa/turmas.csv")


def test_loads_sigaa_sections_from_csv():
    sigaa_input = load_sigaa_input(DATA_FILE)

    assert len(sigaa_input.sections) == 3

    section = sigaa_input.sections[0]

    assert section.course_code == "QXD0176"
    assert section.section_code == "01A"
    assert section.professor == "RENAN GOMES VIEIRA"

    assert section.enrolled == 33
    assert section.capacity == 40


def test_loads_multiple_meetings_for_same_section():
    sigaa_input = load_sigaa_input(DATA_FILE)

    section = sigaa_input.sections[0]

    assert len(section.meetings) == 2

    first = section.meetings[0]
    second = section.meetings[1]

    assert first.day == "QUI"
    assert first.start_time == "10:00"
    assert first.end_time == "12:00"

    assert second.day == "SEX"
    assert second.start_time == "10:00"
    assert second.end_time == "12:00"


def test_converts_enrollment_and_capacity_to_integers():
    sigaa_input = load_sigaa_input(DATA_FILE)

    section = sigaa_input.sections[0]

    assert isinstance(section.enrolled, int)
    assert isinstance(section.capacity, int)