from timetable_revision.domain.sigaa import (
    CourseSection,
    Meeting,
    SigaaInput,
)


def test_represents_section_with_multiple_meetings():
    section = CourseSection(
        course_code="QXD0176",
        section_code="01A",
        professor="RENAN GOMES VIEIRA",
        meetings=(
            Meeting(
                day="QUI",
                start_time="10:00",
                end_time="12:00",
            ),
            Meeting(
                day="SEX",
                start_time="10:00",
                end_time="12:00",
            ),
        ),
        enrolled=33,
        capacity=40,
    )

    assert section.course_code == "QXD0176"
    assert section.section_code == "01A"
    assert section.professor == "RENAN GOMES VIEIRA"

    assert len(section.meetings) == 2

    assert section.meetings[0].day == "QUI"
    assert section.meetings[0].start_time == "10:00"
    assert section.meetings[0].end_time == "12:00"

    assert section.enrolled == 33
    assert section.capacity == 40


def test_sigaa_input_contains_sections():
    section = CourseSection(
        course_code="QXD0176",
        section_code="01A",
        professor="RENAN GOMES VIEIRA",
        meetings=(
            Meeting("QUI", "10:00", "12:00"),
            Meeting("SEX", "10:00", "12:00"),
        ),
        enrolled=33,
        capacity=40,
    )

    sigaa_input = SigaaInput(
        sections=(section,)
    )

    assert len(sigaa_input.sections) == 1
    assert sigaa_input.sections[0] == section