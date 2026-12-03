import pytest

from tests.support.synthetic_timetable.domain.beliefs import BeliefBase
from tests.support.synthetic_timetable.domain.instance import TimetableInstance
from tests.support.synthetic_timetable.domain.perturbations import RoomUnavailable
from tests.support.synthetic_timetable.domain.solution import TimetableSolution
from tests.support.synthetic_timetable.encoding.beliefs import BeliefEncoder
from tests.support.synthetic_timetable.encoding.constraints import HardConstraintEncoder
from tests.support.synthetic_timetable.encoding.decoder import TimetableDecoder
from tests.support.synthetic_timetable.encoding.perturbations import PerturbationEncoder
from tests.support.synthetic_timetable.encoding.variables import VariableMap
from timetable_revision.revision.base import (
    UnrevisableBeliefBaseError,
)
from tests.support.exact_revision import ExactPartialMeetRevision
from timetable_revision.revision.partial_meet_reiter import (
    ReiterPartialMeetRevision,
)
from timetable_revision.sat.pysat_oracle import PySATOracle


def build_revision_context(
    small_instance: TimetableInstance,
    original_solution: TimetableSolution,
    perturbation: RoomUnavailable,
) -> tuple[
    list[list[int]],
    BeliefEncoder,
    VariableMap,
]:
    variable_map = VariableMap(small_instance)

    hard_clauses = HardConstraintEncoder(
        instance=small_instance,
        variable_map=variable_map,
    ).encode()

    belief_base = BeliefBase.from_solution(
        original_solution
    )

    belief_encoder = BeliefEncoder(
        belief_base=belief_base,
        variable_map=variable_map,
    )

    perturbation_clauses = PerturbationEncoder(
        instance=small_instance,
        variable_map=variable_map,
    ).encode(perturbation)

    clauses = (
        hard_clauses
        + belief_encoder.encode()
        + perturbation_clauses
    )

    return clauses, belief_encoder, variable_map


def test_reiter_partial_meet_removes_only_ia_belief(
    small_instance: TimetableInstance,
    original_solution: TimetableSolution,
) -> None:
    perturbation = RoomUnavailable(
        room_id="S101",
        timeslot_id="SEG_08",
    )

    clauses, belief_encoder, _ = (
        build_revision_context(
            small_instance,
            original_solution,
            perturbation,
        )
    )

    result = ReiterPartialMeetRevision(
        oracle=PySATOracle()
    ).revise(
        clauses=clauses,
        belief_encoder=belief_encoder,
    )

    removed_ids = {
        belief.id
        for belief in result.removed_beliefs
    }

    assert removed_ids == {
        "keep::IA::SEG_08::S101"
    }

    retained_ids = {
        belief.id
        for belief in result.retained_beliefs
    }

    assert retained_ids == {
        "keep::GRAFOS::SEG_10::S102",
        "keep::LOGICA::TER_08::S101",
    }


def test_reiter_partial_meet_changes_only_ia(
    small_instance: TimetableInstance,
    original_solution: TimetableSolution,
) -> None:
    perturbation = RoomUnavailable(
        room_id="S101",
        timeslot_id="SEG_08",
    )

    clauses, belief_encoder, variable_map = (
        build_revision_context(
            small_instance,
            original_solution,
            perturbation,
        )
    )

    result = ReiterPartialMeetRevision(
        oracle=PySATOracle()
    ).revise(
        clauses=clauses,
        belief_encoder=belief_encoder,
    )

    revised_solution = TimetableDecoder(
        variable_map
    ).decode(result.model)

    original_by_course = {
        assignment.course_id: assignment
        for assignment
        in original_solution.assignments
    }

    revised_by_course = {
        assignment.course_id: assignment
        for assignment
        in revised_solution.assignments
    }

    changed_courses = {
        course_id
        for course_id in original_by_course
        if original_by_course[course_id]
        != revised_by_course[course_id]
    }

    assert changed_courses == {"IA"}


def test_reiter_partial_meet_keeps_everything_when_compatible(
    small_instance: TimetableInstance,
    original_solution: TimetableSolution,
) -> None:
    perturbation = RoomUnavailable(
        room_id="S102",
        timeslot_id="SEG_08",
    )

    clauses, belief_encoder, _ = (
        build_revision_context(
            small_instance,
            original_solution,
            perturbation,
        )
    )

    result = ReiterPartialMeetRevision(
        oracle=PySATOracle()
    ).revise(
        clauses=clauses,
        belief_encoder=belief_encoder,
    )

    assert len(result.remainders) == 1
    assert len(result.retained_beliefs) == 3
    assert result.removed_beliefs == ()


def test_reiter_partial_meet_finds_same_remainders_as_exact(
    small_instance: TimetableInstance,
    original_solution: TimetableSolution,
) -> None:
    variable_map = VariableMap(
        small_instance
    )

    hard_clauses = HardConstraintEncoder(
        instance=small_instance,
        variable_map=variable_map,
    ).encode()

    belief_base = BeliefBase.from_solution(
        original_solution
    )

    belief_encoder = BeliefEncoder(
        belief_base=belief_base,
        variable_map=variable_map,
    )

    ia_variable = variable_map.get(
        course_id="IA",
        timeslot_id="SEG_08",
        room_id="S101",
    )

    grafos_variable = variable_map.get(
        course_id="GRAFOS",
        timeslot_id="SEG_10",
        room_id="S102",
    )

    conflict_clause = [
        -ia_variable,
        -grafos_variable,
    ]

    clauses = (
        hard_clauses
        + belief_encoder.encode()
        + [conflict_clause]
    )

    exact_result = ExactPartialMeetRevision(
        oracle=PySATOracle()
    ).revise(
        clauses=clauses,
        belief_encoder=belief_encoder,
    )

    reiter_result = ReiterPartialMeetRevision(
        oracle=PySATOracle()
    ).revise(
        clauses=clauses,
        belief_encoder=belief_encoder,
    )

    exact_remainders = {
        frozenset(
            belief.id
            for belief in remainder
        )
        for remainder
        in exact_result.remainders
    }

    reiter_remainders = {
        frozenset(
            belief.id
            for belief in remainder
        )
        for remainder
        in reiter_result.remainders
    }

    assert reiter_remainders == exact_remainders

    assert len(
        reiter_result.selected_remainder
    ) == len(
        exact_result.selected_remainder
    )

    assert len(
        reiter_result.removed_beliefs
    ) == len(
        exact_result.removed_beliefs
    )


def test_reiter_partial_meet_rejects_inconsistent_background(
    small_instance: TimetableInstance,
    original_solution: TimetableSolution,
) -> None:
    perturbation = RoomUnavailable(
        room_id="S102",
        timeslot_id="SEG_08",
    )

    clauses, belief_encoder, variable_map = (
        build_revision_context(
            small_instance,
            original_solution,
            perturbation,
        )
    )

    variable = variable_map.get(
        course_id="IA",
        timeslot_id="SEG_08",
        room_id="S101",
    )

    inconsistent_clauses = (
        clauses
        + [[variable]]
        + [[-variable]]
    )

    with pytest.raises(
        UnrevisableBeliefBaseError,
        match="restrições protegidas",
    ):
        ReiterPartialMeetRevision(
            oracle=PySATOracle()
        ).revise(
            clauses=inconsistent_clauses,
            belief_encoder=belief_encoder,
        )