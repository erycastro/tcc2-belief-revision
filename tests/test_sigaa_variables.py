from pathlib import Path

from timetable_revision.domain.sigaa import Meeting
from timetable_revision.encoding.sigaa_variables import (
    SectionTimeAtom,
    SigaaVariableMap,
)
from timetable_revision.io.sigaa_csv_loader import (
    load_sigaa_input,
)


DATA_FILE = Path("data/sigaa/turmas.csv")


def test_creates_variable_for_section_and_meeting():
    sigaa_input = load_sigaa_input(DATA_FILE)

    variable_map = SigaaVariableMap(sigaa_input)

    atom = SectionTimeAtom(
        course_code="QXD0176",
        section_code="01A",
        meeting=Meeting(
            day="QUI",
            start_time="10:00",
            end_time="12:00",
        ),
    )

    variable = variable_map.get_variable(atom)

    assert isinstance(variable, int)
    assert variable > 0


def test_recovers_atom_from_variable():
    sigaa_input = load_sigaa_input(DATA_FILE)

    variable_map = SigaaVariableMap(sigaa_input)

    atom = SectionTimeAtom(
        course_code="QXD0176",
        section_code="01A",
        meeting=Meeting(
            day="QUI",
            start_time="10:00",
            end_time="12:00",
        ),
    )

    variable = variable_map.get_variable(atom)

    recovered_atom = variable_map.get_atom(variable)

    assert recovered_atom == atom


def test_creates_cartesian_product_of_sections_and_meetings():
    sigaa_input = load_sigaa_input(DATA_FILE)

    variable_map = SigaaVariableMap(sigaa_input)

    unique_meetings = {
        meeting
        for section in sigaa_input.sections
        for meeting in section.meetings
    }

    expected_variables = (
        len(sigaa_input.sections)
        * len(unique_meetings)
    )

    assert len(variable_map) == expected_variables