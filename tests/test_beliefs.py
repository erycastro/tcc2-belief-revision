from timetable_revision.domain.beliefs import BeliefBase
from timetable_revision.domain.instance import TimetableInstance
from timetable_revision.domain.solution import TimetableSolution
from timetable_revision.encoding.beliefs import BeliefEncoder
from timetable_revision.encoding.constraints import HardConstraintEncoder
from timetable_revision.encoding.variables import VariableMap
from timetable_revision.sat.pysat_oracle import PySATOracle


def create_belief_encoder(
    small_instance: TimetableInstance,
    original_solution: TimetableSolution,
) -> tuple[BeliefEncoder, VariableMap]:
    variable_map = VariableMap(small_instance)
    belief_base = BeliefBase.from_solution(original_solution)

    encoder = BeliefEncoder(
        belief_base=belief_base,
        variable_map=variable_map,
    )

    return encoder, variable_map


def test_creates_one_belief_for_each_original_assignment(
    original_solution: TimetableSolution,
) -> None:
    belief_base = BeliefBase.from_solution(original_solution)

    assert len(belief_base.beliefs) == len(
        original_solution.assignments
    )

    belief_assignments = {
        belief.assignment
        for belief in belief_base.beliefs
    }

    assert belief_assignments == set(
        original_solution.assignments
    )


def test_assigns_unique_selectors_after_assignment_variables(
    small_instance: TimetableInstance,
    original_solution: TimetableSolution,
) -> None:
    encoder, variable_map = create_belief_encoder(
        small_instance,
        original_solution,
    )

    selectors = encoder.assumptions

    assert len(selectors) == len(original_solution.assignments)
    assert len(set(selectors)) == len(selectors)

    assert all(
        selector > len(variable_map)
        for selector in selectors
    )


def test_activating_all_beliefs_preserves_original_solution(
    small_instance: TimetableInstance,
    original_solution: TimetableSolution,
) -> None:
    encoder, variable_map = create_belief_encoder(
        small_instance,
        original_solution,
    )

    hard_clauses = HardConstraintEncoder(
        instance=small_instance,
        variable_map=variable_map,
    ).encode()

    clauses = hard_clauses + encoder.encode()

    result = PySATOracle().solve(
        clauses=clauses,
        assumptions=encoder.assumptions,
    )

    assert result.satisfiable
    assert result.model is not None

    for assignment in original_solution.assignments:
        assignment_variable = variable_map.get(
            course_id=assignment.course_id,
            timeslot_id=assignment.timeslot_id,
            room_id=assignment.room_id,
        )

        assert assignment_variable in result.model


def test_deactivating_belief_allows_assignment_to_change(
    small_instance: TimetableInstance,
    original_solution: TimetableSolution,
) -> None:
    encoder, variable_map = create_belief_encoder(
        small_instance,
        original_solution,
    )

    hard_clauses = HardConstraintEncoder(
        instance=small_instance,
        variable_map=variable_map,
    ).encode()

    belief_clauses = encoder.encode()

    ia_belief_id = "keep::IA::SEG_08::S101"
    ia_selector = encoder.selector_for(ia_belief_id)

    ia_original_assignment = variable_map.get(
        course_id="IA",
        timeslot_id="SEG_08",
        room_id="S101",
    )

    other_selectors = tuple(
        selector
        for selector in encoder.assumptions
        if selector != ia_selector
    )

    result = PySATOracle().solve(
        clauses=(
            hard_clauses
            + belief_clauses
            + [[-ia_original_assignment]]
        ),
        assumptions=other_selectors,
    )

    assert result.satisfiable
    assert result.model is not None
    assert -ia_original_assignment in result.model


def test_unsat_core_identifies_conflicting_belief(
    small_instance: TimetableInstance,
    original_solution: TimetableSolution,
) -> None:
    encoder, variable_map = create_belief_encoder(
        small_instance,
        original_solution,
    )

    hard_clauses = HardConstraintEncoder(
        instance=small_instance,
        variable_map=variable_map,
    ).encode()

    ia_belief_id = "keep::IA::SEG_08::S101"
    ia_selector = encoder.selector_for(ia_belief_id)

    ia_original_assignment = variable_map.get(
        course_id="IA",
        timeslot_id="SEG_08",
        room_id="S101",
    )

    result = PySATOracle().solve(
        clauses=(
            hard_clauses
            + encoder.encode()
            + [[-ia_original_assignment]]
        ),
        assumptions=encoder.assumptions,
    )

    assert not result.satisfiable
    assert result.unsat_core is not None
    assert ia_selector in result.unsat_core

    conflicting_beliefs = encoder.beliefs_from_core(
        result.unsat_core
    )

    assert any(
        belief.id == ia_belief_id
        for belief in conflicting_beliefs
    )