from pathlib import Path

from timetable_revision.encoding.sigaa_constraints import (
    SigaaHardConstraintEncoder,
)
from timetable_revision.encoding.sigaa_variables import (
    SectionTimeAtom,
    SigaaVariableMap,
)
from timetable_revision.io.sigaa_csv_loader import (
    load_sigaa_input,
)
from timetable_revision.sat.pysat_oracle import (
    PySATOracle,
)


DATA_FILE = Path("data/sigaa/turmas.csv")


def _variables_for_first_section(
    sigaa_input,
    variable_map,
):
    section = sigaa_input.sections[0]

    meetings = []

    for current_section in sigaa_input.sections:
        for meeting in current_section.meetings:
            if meeting not in meetings:
                meetings.append(meeting)

    return [
        variable_map.get_variable(
            SectionTimeAtom(
                course_code=section.course_code,
                section_code=section.section_code,
                meeting=meeting,
            )
        )
        for meeting in meetings
    ]


def test_accepts_correct_number_of_meetings():
    sigaa_input = load_sigaa_input(DATA_FILE)

    variable_map = SigaaVariableMap(
        sigaa_input
    )

    encoder = SigaaHardConstraintEncoder(
        sigaa_input,
        variable_map,
    )

    clauses = encoder.encode()

    variables = _variables_for_first_section(
        sigaa_input,
        variable_map,
    )

    assumptions = (
        variables[0],
        variables[1],
        *[-variable for variable in variables[2:]],
    )

    result = PySATOracle().solve(
        clauses,
        assumptions=assumptions,
    )

    assert result.satisfiable


def test_rejects_too_few_meetings():
    sigaa_input = load_sigaa_input(DATA_FILE)

    variable_map = SigaaVariableMap(
        sigaa_input
    )

    encoder = SigaaHardConstraintEncoder(
        sigaa_input,
        variable_map,
    )

    clauses = encoder.encode()

    variables = _variables_for_first_section(
        sigaa_input,
        variable_map,
    )

    assumptions = (
        variables[0],
        *[-variable for variable in variables[1:]],
    )

    result = PySATOracle().solve(
        clauses,
        assumptions=assumptions,
    )

    assert not result.satisfiable


def test_rejects_too_many_meetings():
    sigaa_input = load_sigaa_input(DATA_FILE)

    variable_map = SigaaVariableMap(
        sigaa_input
    )

    encoder = SigaaHardConstraintEncoder(
        sigaa_input,
        variable_map,
    )

    clauses = encoder.encode()

    variables = _variables_for_first_section(
        sigaa_input,
        variable_map,
    )

    assumptions = (
        variables[0],
        variables[1],
        variables[2],
    )

    result = PySATOracle().solve(
        clauses,
        assumptions=assumptions,
    )

    assert not result.satisfiable

def test_rejects_professor_conflict():
    sigaa_input = load_sigaa_input(DATA_FILE)

    variable_map = SigaaVariableMap(
        sigaa_input
    )

    encoder = SigaaHardConstraintEncoder(
        sigaa_input,
        variable_map,
    )

    clauses = encoder.encode()

    meeting = sigaa_input.sections[0].meetings[0]

    first_atom = SectionTimeAtom(
        course_code="QXD0176",
        section_code="01A",
        meeting=meeting,
    )

    second_atom = SectionTimeAtom(
        course_code="QXD0176",
        section_code="02A",
        meeting=meeting,
    )

    first_variable = variable_map.get_variable(
        first_atom
    )

    second_variable = variable_map.get_variable(
        second_atom
    )

    result = PySATOracle().solve(
        clauses,
        assumptions=(
            first_variable,
            second_variable,
        ),
    )

    assert not result.satisfiable

def test_encodes_professor_conflict_as_binary_clause():
    sigaa_input = load_sigaa_input(DATA_FILE)

    variable_map = SigaaVariableMap(
        sigaa_input
    )

    encoder = SigaaHardConstraintEncoder(
        sigaa_input,
        variable_map,
    )

    clauses = encoder.encode()

    meeting = sigaa_input.sections[0].meetings[0]

    first_variable = variable_map.get_variable(
        SectionTimeAtom(
            course_code="QXD0176",
            section_code="01A",
            meeting=meeting,
        )
    )

    second_variable = variable_map.get_variable(
        SectionTimeAtom(
            course_code="QXD0176",
            section_code="02A",
            meeting=meeting,
        )
    )

    assert [
        -first_variable,
        -second_variable,
    ] in clauses