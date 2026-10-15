from pathlib import Path

from timetable_revision.domain.sigaa import (
    Meeting,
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


def _build_variable_map():
    sigaa = load_sigaa_dataframe(
        SIGAA_FILE
    )

    allocations = explode_sigaa_allocations(
        sigaa
    )

    preferences = load_professor_preferences(
        PREFERENCES_FILE
    )

    candidates = build_allocation_candidates(
        allocations,
        preferences,
    )

    return AllocationVariableMap(
        candidates
    )


def test_builds_allocation_variables():
    variable_map = _build_variable_map()

    assert len(variable_map) == 12


def test_maps_allocation_atom_to_variable_and_back():
    variable_map = _build_variable_map()

    atom = AllocationAtom(
        course_code="QXD0176",
        section_code="01A",
        meeting=Meeting(
            day="QUI",
            start_time="10:00",
            end_time="12:00",
        ),
        professor="RENAN GOMES VIEIRA",
    )

    variable = variable_map.get_variable(
        atom
    )

    assert variable > 0

    assert (
        variable_map.get_atom(variable)
        == atom
    )