from pathlib import Path

from timetable_revision.domain.sigaa import Meeting
from timetable_revision.domain.sigaa_perturbations import (
    SectionTimeUnavailable,
)
from timetable_revision.encoding.sigaa_perturbations import (
    SigaaPerturbationEncoder,
)
from timetable_revision.encoding.sigaa_variables import (
    SectionTimeAtom,
    SigaaVariableMap,
)
from timetable_revision.io.sigaa_csv_loader import (
    load_sigaa_input,
)


DATA_FILE = Path("data/sigaa/turmas.csv")


def test_encodes_unavailable_section_time():
    sigaa_input = load_sigaa_input(DATA_FILE)

    variable_map = SigaaVariableMap(sigaa_input)

    perturbation = SectionTimeUnavailable(
        course_code="QXD0176",
        section_code="01A",
        meeting=Meeting(
            day="QUI",
            start_time="10:00",
            end_time="12:00",
        ),
    )

    encoder = SigaaPerturbationEncoder(
        variable_map
    )

    clauses = encoder.encode(
        perturbation
    )

    atom = SectionTimeAtom(
        course_code="QXD0176",
        section_code="01A",
        meeting=Meeting(
            day="QUI",
            start_time="10:00",
            end_time="12:00",
        ),
    )

    variable = variable_map.get_variable(
        atom
    )

    assert clauses == [[-variable]]

def test_perturbation_negates_existing_atom():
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

    variable = variable_map.get_variable(
        atom
    )

    perturbation = SectionTimeUnavailable(
        course_code="QXD0176",
        section_code="01A",
        meeting=atom.meeting,
    )

    encoder = SigaaPerturbationEncoder(
        variable_map
    )

    assert encoder.encode(
        perturbation
    ) == [[-variable]]