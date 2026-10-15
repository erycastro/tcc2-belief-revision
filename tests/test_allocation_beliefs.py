from pathlib import Path

from timetable_revision.domain.allocation_beliefs import (
    AllocationBeliefBase,
)
from timetable_revision.io.sigaa_dataframe import (
    explode_sigaa_allocations,
    load_sigaa_dataframe,
)


SIGAA_FILE = Path(
    "data/sigaa/turmas.csv"
)


def test_builds_beliefs_from_current_allocations():
    dataframe = load_sigaa_dataframe(
        SIGAA_FILE
    )

    allocations = explode_sigaa_allocations(
        dataframe
    )

    belief_base = (
        AllocationBeliefBase.from_allocations(
            allocations
        )
    )

    assert len(belief_base.beliefs) == 6

    first = belief_base.beliefs[0]

    assert first.course_code == "QXD0176"
    assert first.section_code == "01A"

    assert (
        first.professor
        == "RENAN GOMES VIEIRA"
    )

    assert first.meeting.day == "QUI"
    assert first.meeting.start_time == "10:00"
    assert first.meeting.end_time == "12:00"

from timetable_revision.encoding.allocation_beliefs import (
    AllocationBeliefEncoder,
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

    belief_base = (
        AllocationBeliefBase.from_allocations(
            allocations
        )
    )

    belief_encoder = AllocationBeliefEncoder(
        belief_base,
        variable_map,
    )

    return (
        belief_base,
        variable_map,
        belief_encoder,
    )


def test_encodes_current_allocation_as_belief():
    (
        belief_base,
        variable_map,
        belief_encoder,
    ) = _build_problem()

    belief = belief_base.beliefs[0]

    selector = belief_encoder.selector_for(
        belief
    )

    variable = variable_map.get_variable(
        AllocationAtom(
            course_code=belief.course_code,
            section_code=belief.section_code,
            meeting=belief.meeting,
            professor=belief.professor,
        )
    )

    clauses = belief_encoder.encode()

    assert [-selector, variable] in clauses


def test_allocation_belief_selectors_start_after_domain_variables():
    (
        _,
        variable_map,
        belief_encoder,
    ) = _build_problem()

    assert all(
        selector > len(variable_map)
        for selector
        in belief_encoder.assumptions
    )