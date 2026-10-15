from pathlib import Path

from timetable_revision.domain.allocation_perturbations import (
    ProfessorUnavailable,
)
from timetable_revision.domain.sigaa import (
    Meeting,
)
from timetable_revision.encoding.allocation_perturbations import (
    AllocationPerturbationEncoder,
)
from timetable_revision.encoding.allocation_variables import (
    AllocationAtom,
    AllocationVariableMap,
)
from timetable_revision.io.professor_preferences_loader import (
    load_professor_preferences,
)
from timetable_revision.io.sigaa_dataframe import (
    build_allocation_candidates,
    explode_sigaa_allocations,
    load_sigaa_dataframe,
)


SIGAA_FILE = Path(
    "data/sigaa/turmas.csv"
)

PREFERENCES_FILE = Path(
    "data/sigaa/preferencias.csv"
)


def _build_problem():
    dataframe = load_sigaa_dataframe(
        SIGAA_FILE
    )

    allocations = explode_sigaa_allocations(
        dataframe
    )

    preferences = load_professor_preferences(
        PREFERENCES_FILE
    )

    candidates = build_allocation_candidates(
        allocations,
        preferences,
    )

    variable_map = AllocationVariableMap(
        candidates
    )

    encoder = AllocationPerturbationEncoder(
        variable_map
    )

    return variable_map, encoder


def test_encodes_professor_unavailability():
    variable_map, encoder = (
        _build_problem()
    )

    meeting = Meeting(
        "QUI",
        "10:00",
        "12:00",
    )

    perturbation = ProfessorUnavailable(
        professor="RENAN GOMES VIEIRA",
        meeting=meeting,
    )

    clauses = encoder.encode(
        perturbation
    )

    variable = variable_map.get_variable(
        AllocationAtom(
            course_code="QXD0176",
            section_code="01A",
            meeting=meeting,
            professor="RENAN GOMES VIEIRA",
        )
    )

    assert [-variable] in clauses


def test_does_not_block_professor_at_other_times():
    variable_map, encoder = (
        _build_problem()
    )

    perturbation = ProfessorUnavailable(
        professor="RENAN GOMES VIEIRA",
        meeting=Meeting(
            "QUI",
            "10:00",
            "12:00",
        ),
    )

    clauses = encoder.encode(
        perturbation
    )

    friday_variable = (
        variable_map.get_variable(
            AllocationAtom(
                course_code="QXD0176",
                section_code="01A",
                meeting=Meeting(
                    "SEX",
                    "10:00",
                    "12:00",
                ),
                professor=(
                    "RENAN GOMES VIEIRA"
                ),
            )
        )
    )

    assert [
        -friday_variable
    ] not in clauses