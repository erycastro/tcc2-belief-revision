from pathlib import Path

from timetable_revision.encoding.sigaa_decoder import (
    SigaaDecoder,
)
from timetable_revision.encoding.sigaa_variables import (
    SectionTimeAtom,
    SigaaVariableMap,
)
from timetable_revision.io.sigaa_csv_loader import (
    load_sigaa_input,
)


DATA_FILE = Path("data/sigaa/turmas.csv")


def test_decodes_selected_meetings():
    sigaa_input = load_sigaa_input(
        DATA_FILE
    )

    variable_map = SigaaVariableMap(
        sigaa_input
    )

    first_section = sigaa_input.sections[0]

    selected_variables = []

    for meeting in first_section.meetings:
        atom = SectionTimeAtom(
            course_code=first_section.course_code,
            section_code=first_section.section_code,
            meeting=meeting,
        )

        selected_variables.append(
            variable_map.get_variable(atom)
        )

    decoder = SigaaDecoder(
        sigaa_input,
        variable_map,
    )

    revised = decoder.decode(
        tuple(selected_variables)
    )

    revised_section = revised.sections[0]

    assert (
        revised_section.course_code
        == "QXD0176"
    )

    assert (
        revised_section.section_code
        == "01A"
    )

    assert (
        revised_section.meetings
        == first_section.meetings
    )

def test_ignores_selector_variables():
    sigaa_input = load_sigaa_input(
        DATA_FILE
    )

    variable_map = SigaaVariableMap(
        sigaa_input
    )

    section = sigaa_input.sections[0]

    atom = SectionTimeAtom(
        course_code=section.course_code,
        section_code=section.section_code,
        meeting=section.meetings[0],
    )

    domain_variable = (
        variable_map.get_variable(atom)
    )

    fake_selector = (
        len(variable_map) + 1
    )

    decoder = SigaaDecoder(
        sigaa_input,
        variable_map,
    )

    revised = decoder.decode(
        (
            domain_variable,
            fake_selector,
        )
    )

    revised_section = revised.sections[0]

    assert len(
        revised_section.meetings
    ) == 1

    assert (
        revised_section.meetings[0]
        == section.meetings[0]
    )

def test_preserves_section_metadata():
    sigaa_input = load_sigaa_input(
        DATA_FILE
    )

    variable_map = SigaaVariableMap(
        sigaa_input
    )

    original = sigaa_input.sections[0]

    atom = SectionTimeAtom(
        course_code=original.course_code,
        section_code=original.section_code,
        meeting=original.meetings[0],
    )

    variable = variable_map.get_variable(
        atom
    )

    decoder = SigaaDecoder(
        sigaa_input,
        variable_map,
    )

    revised = decoder.decode(
        (variable,)
    )

    section = revised.sections[0]

    assert (
        section.professor
        == original.professor
    )

    assert (
        section.enrolled
        == original.enrolled
    )

    assert (
        section.capacity
        == original.capacity
    )