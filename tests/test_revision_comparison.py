from tests.support.synthetic_timetable.domain.beliefs import BeliefBase
from tests.support.synthetic_timetable.domain.instance import TimetableInstance
from tests.support.synthetic_timetable.domain.perturbations import RoomUnavailable
from tests.support.synthetic_timetable.domain.solution import TimetableSolution
from tests.support.synthetic_timetable.encoding.beliefs import BeliefEncoder
from tests.support.synthetic_timetable.encoding.constraints import HardConstraintEncoder
from tests.support.synthetic_timetable.encoding.perturbations import PerturbationEncoder
from tests.support.synthetic_timetable.encoding.variables import VariableMap
from tests.support.exact_revision import ExactKernelRevision
from tests.support.exact_revision import ExactPartialMeetRevision
from timetable_revision.sat.pysat_oracle import PySATOracle


def build_context(
    small_instance: TimetableInstance,
    original_solution: TimetableSolution,
    perturbation: RoomUnavailable,
):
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

    return clauses, belief_encoder


def test_kernel_and_partial_meet_have_same_cost_on_simple_perturbation(
    small_instance: TimetableInstance,
    original_solution: TimetableSolution,
) -> None:
    perturbation = RoomUnavailable(
        room_id="S101",
        timeslot_id="SEG_08",
    )

    clauses, belief_encoder = build_context(
        small_instance,
        original_solution,
        perturbation,
    )

    kernel_result = ExactKernelRevision(
        oracle=PySATOracle()
    ).revise(
        clauses=clauses,
        belief_encoder=belief_encoder,
    )

    partial_meet_result = ExactPartialMeetRevision(
        oracle=PySATOracle()
    ).revise(
        clauses=clauses,
        belief_encoder=belief_encoder,
    )

    assert len(kernel_result.removed_beliefs) == 1
    assert len(partial_meet_result.removed_beliefs) == 1

    assert (
        len(kernel_result.removed_beliefs)
        ==
        len(partial_meet_result.removed_beliefs)
    )


def test_kernel_and_partial_meet_keep_everything_when_no_revision_is_needed(
    small_instance: TimetableInstance,
    original_solution: TimetableSolution,
) -> None:
    perturbation = RoomUnavailable(
        room_id="S102",
        timeslot_id="SEG_08",
    )

    clauses, belief_encoder = build_context(
        small_instance,
        original_solution,
        perturbation,
    )

    kernel_result = ExactKernelRevision(
        oracle=PySATOracle()
    ).revise(
        clauses=clauses,
        belief_encoder=belief_encoder,
    )

    partial_meet_result = ExactPartialMeetRevision(
        oracle=PySATOracle()
    ).revise(
        clauses=clauses,
        belief_encoder=belief_encoder,
    )

    assert kernel_result.removed_beliefs == ()
    assert partial_meet_result.removed_beliefs == ()

    assert len(kernel_result.retained_beliefs) == 3
    assert len(partial_meet_result.retained_beliefs) == 3

def test_kernel_and_partial_meet_reach_same_minimum_change_cost(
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

    ia = variable_map.get(
        course_id="IA",
        timeslot_id="SEG_08",
        room_id="S101",
    )

    grafos = variable_map.get(
        course_id="GRAFOS",
        timeslot_id="SEG_10",
        room_id="S102",
    )

    logica = variable_map.get(
        course_id="LOGICA",
        timeslot_id="TER_08",
        room_id="S101",
    )

    # Dois conflitos sobrepostos:
    # {IA, GRAFOS}
    # {GRAFOS, LOGICA}
    conflict_clauses = [
        [-ia, -grafos],
        [-grafos, -logica],
    ]

    clauses = (
        hard_clauses
        + belief_encoder.encode()
        + conflict_clauses
    )

    kernel_result = ExactKernelRevision(
        oracle=PySATOracle()
    ).revise(
        clauses=clauses,
        belief_encoder=belief_encoder,
    )

    partial_meet_result = ExactPartialMeetRevision(
        oracle=PySATOracle()
    ).revise(
        clauses=clauses,
        belief_encoder=belief_encoder,
    )

    assert len(kernel_result.removed_beliefs) == 1
    assert len(partial_meet_result.removed_beliefs) == 1

    assert (
        len(kernel_result.removed_beliefs)
        ==
        len(partial_meet_result.removed_beliefs)
    )

