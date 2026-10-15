from pathlib import Path

from timetable_revision.domain.sigaa_beliefs import (
    SigaaBeliefBase,
)
from timetable_revision.encoding.sigaa_beliefs import (
    SigaaBeliefEncoder,
)
from timetable_revision.encoding.sigaa_variables import (
    SectionTimeAtom,
    SigaaVariableMap,
)
from timetable_revision.io.sigaa_csv_loader import (
    load_sigaa_input,
)


DATA_FILE = Path("data/sigaa/turmas.csv")


def test_encodes_one_clause_for_each_belief():
    sigaa_input = load_sigaa_input(DATA_FILE)

    variable_map = SigaaVariableMap(sigaa_input)

    belief_base = SigaaBeliefBase.from_sigaa_input(
        sigaa_input
    )

    encoder = SigaaBeliefEncoder(
        belief_base,
        variable_map,
    )

    clauses = encoder.encode()

    assert len(clauses) == len(belief_base.beliefs)


def test_selector_variables_come_after_domain_variables():
    sigaa_input = load_sigaa_input(DATA_FILE)

    variable_map = SigaaVariableMap(sigaa_input)

    belief_base = SigaaBeliefBase.from_sigaa_input(
        sigaa_input
    )

    encoder = SigaaBeliefEncoder(
        belief_base,
        variable_map,
    )

    first_belief = belief_base.beliefs[0]

    selector = encoder.selector_for(
        first_belief
    )

    assert selector > len(variable_map)


def test_clause_connects_selector_to_correct_atom():
    sigaa_input = load_sigaa_input(DATA_FILE)

    variable_map = SigaaVariableMap(sigaa_input)

    belief_base = SigaaBeliefBase.from_sigaa_input(
        sigaa_input
    )

    encoder = SigaaBeliefEncoder(
        belief_base,
        variable_map,
    )

    belief = belief_base.beliefs[0]

    selector = encoder.selector_for(belief)

    atom = SectionTimeAtom(
        course_code=belief.course_code,
        section_code=belief.section_code,
        meeting=belief.meeting,
    )

    variable = variable_map.get_variable(atom)

    clauses = encoder.encode()

    assert [-selector, variable] in clauses


def test_exposes_all_selectors_as_assumptions():
    sigaa_input = load_sigaa_input(DATA_FILE)

    variable_map = SigaaVariableMap(sigaa_input)

    belief_base = SigaaBeliefBase.from_sigaa_input(
        sigaa_input
    )

    encoder = SigaaBeliefEncoder(
        belief_base,
        variable_map,
    )

    assert len(encoder.assumptions) == 6

    for belief in belief_base.beliefs:
        selector = encoder.selector_for(belief)

        assert selector in encoder.assumptions
        assert encoder.belief_for_selector(selector) == belief