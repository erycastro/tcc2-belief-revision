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
from tests.support.exact_revision import ExactKernelRevision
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


def test_finds_ia_belief_as_only_kernel(
    small_instance: TimetableInstance,
    original_solution: TimetableSolution,
) -> None:
    perturbation = RoomUnavailable(
        room_id="S101",
        timeslot_id="SEG_08",
    )

    clauses, belief_encoder, _ = build_revision_context(
        small_instance,
        original_solution,
        perturbation,
    )

    result = ExactKernelRevision(
        oracle=PySATOracle()
    ).revise(
        clauses=clauses,
        belief_encoder=belief_encoder,
    )

    kernel_ids = tuple(
        tuple(
            belief.id
            for belief in kernel
        )
        for kernel in result.kernels
    )

    assert kernel_ids == (
        ("keep::IA::SEG_08::S101",),
    )

    assert tuple(
        belief.id
        for belief in result.removed_beliefs
    ) == (
        "keep::IA::SEG_08::S101",
    )


def test_kernel_revision_changes_only_ia(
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

    result = ExactKernelRevision(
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
        for assignment in original_solution.assignments
    }

    revised_by_course = {
        assignment.course_id: assignment
        for assignment in revised_solution.assignments
    }

    changed_courses = {
        course_id
        for course_id in original_by_course
        if original_by_course[course_id]
        != revised_by_course[course_id]
    }

    assert changed_courses == {"IA"}

    assert len(result.removed_beliefs) == 1
    assert len(result.retained_beliefs) == 2


def test_keeps_all_beliefs_when_perturbation_is_compatible(
    small_instance: TimetableInstance,
    original_solution: TimetableSolution,
) -> None:
    perturbation = RoomUnavailable(
        room_id="S102",
        timeslot_id="SEG_08",
    )

    clauses, belief_encoder, _ = build_revision_context(
        small_instance,
        original_solution,
        perturbation,
    )

    result = ExactKernelRevision(
        oracle=PySATOracle()
    ).revise(
        clauses=clauses,
        belief_encoder=belief_encoder,
    )

    assert result.kernels == ()
    assert result.removed_beliefs == ()
    assert len(result.retained_beliefs) == 3


def test_rejects_inconsistent_protected_constraints(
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

    assignment_variable = variable_map.get(
        course_id="IA",
        timeslot_id="SEG_08",
        room_id="S101",
    )

    inconsistent_clauses = (
        clauses
        + [[assignment_variable]]
        + [[-assignment_variable]]
    )

    revision = ExactKernelRevision(
        oracle=PySATOracle()
    )

    with pytest.raises(
        UnrevisableBeliefBaseError,
        match="restrições protegidas",
    ):
        revision.revise(
            clauses=inconsistent_clauses,
            belief_encoder=belief_encoder,
        )

def test_finds_minimum_incision_for_overlapping_kernels(
    small_instance: TimetableInstance,
    original_solution: TimetableSolution,
) -> None:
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

    logica_variable = variable_map.get(
        course_id="LOGICA",
        timeslot_id="TER_08",
        room_id="S101",
    )

    # Criamos propositalmente dois conflitos:
    #
    # IA e GRAFOS não podem manter simultaneamente
    # suas alocações originais.
    #
    # GRAFOS e LOGICA também não podem manter
    # simultaneamente suas alocações originais.
    protected_conflict_clauses = [
        [-ia_variable, -grafos_variable],
        [-grafos_variable, -logica_variable],
    ]

    clauses = (
        hard_clauses
        + belief_encoder.encode()
        + protected_conflict_clauses
    )

    result = ExactKernelRevision(
        oracle=PySATOracle()
    ).revise(
        clauses=clauses,
        belief_encoder=belief_encoder,
    )

    kernel_ids = {
        frozenset(
            belief.id
            for belief in kernel
        )
        for kernel in result.kernels
    }

    assert kernel_ids == {
        frozenset(
            {
                "keep::IA::SEG_08::S101",
                "keep::GRAFOS::SEG_10::S102",
            }
        ),
        frozenset(
            {
                "keep::GRAFOS::SEG_10::S102",
                "keep::LOGICA::TER_08::S101",
            }
        ),
    }

    removed_ids = {
        belief.id
        for belief in result.removed_beliefs
    }

    assert removed_ids == {
        "keep::GRAFOS::SEG_10::S102"
    }

    retained_ids = {
        belief.id
        for belief in result.retained_beliefs
    }

    assert retained_ids == {
        "keep::IA::SEG_08::S101",
        "keep::LOGICA::TER_08::S101",
    }