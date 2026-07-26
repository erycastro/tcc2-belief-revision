import pytest

from timetable_revision.domain.beliefs import BeliefBase
from timetable_revision.domain.instance import TimetableInstance
from timetable_revision.domain.models import Assignment
from timetable_revision.domain.perturbations import RoomUnavailable
from timetable_revision.domain.solution import TimetableSolution
from timetable_revision.encoding.beliefs import BeliefEncoder
from timetable_revision.encoding.constraints import HardConstraintEncoder
from timetable_revision.encoding.decoder import TimetableDecoder
from timetable_revision.encoding.perturbations import PerturbationEncoder
from timetable_revision.encoding.variables import VariableMap
from timetable_revision.sat.pysat_oracle import PySATOracle


def test_room_unavailability_forbids_room_for_every_course(
    small_instance: TimetableInstance,
) -> None:
    variable_map = VariableMap(small_instance)

    perturbation = RoomUnavailable(
        room_id="S101",
        timeslot_id="SEG_08",
    )

    clauses = PerturbationEncoder(
        instance=small_instance,
        variable_map=variable_map,
    ).encode(perturbation)

    expected_clauses = [
        [
            -variable_map.get(
                course_id=course.id,
                timeslot_id="SEG_08",
                room_id="S101",
            )
        ]
        for course in small_instance.courses
    ]

    assert clauses == expected_clauses


def test_rejects_unknown_room(
    small_instance: TimetableInstance,
) -> None:
    variable_map = VariableMap(small_instance)

    perturbation = RoomUnavailable(
        room_id="SALA_INEXISTENTE",
        timeslot_id="SEG_08",
    )

    encoder = PerturbationEncoder(
        instance=small_instance,
        variable_map=variable_map,
    )

    with pytest.raises(
        ValueError,
        match="não existe na instância",
    ):
        encoder.encode(perturbation)


def test_rejects_unknown_timeslot(
    small_instance: TimetableInstance,
) -> None:
    variable_map = VariableMap(small_instance)

    perturbation = RoomUnavailable(
        room_id="S101",
        timeslot_id="HORARIO_INEXISTENTE",
    )

    encoder = PerturbationEncoder(
        instance=small_instance,
        variable_map=variable_map,
    )

    with pytest.raises(
        ValueError,
        match="não existe na instância",
    ):
        encoder.encode(perturbation)


def test_room_unavailability_requires_only_ia_to_change(
    small_instance: TimetableInstance,
    original_solution: TimetableSolution,
) -> None:
    variable_map = VariableMap(small_instance)

    hard_clauses = HardConstraintEncoder(
        instance=small_instance,
        variable_map=variable_map,
    ).encode()

    belief_base = BeliefBase.from_solution(original_solution)

    belief_encoder = BeliefEncoder(
        belief_base=belief_base,
        variable_map=variable_map,
    )

    belief_clauses = belief_encoder.encode()

    perturbation = RoomUnavailable(
        room_id="S101",
        timeslot_id="SEG_08",
    )

    perturbation_clauses = PerturbationEncoder(
        instance=small_instance,
        variable_map=variable_map,
    ).encode(perturbation)

    all_clauses = (
        hard_clauses
        + belief_clauses
        + perturbation_clauses
    )

    oracle = PySATOracle()

    # Com todas as crenças ativas, a fórmula fica inconsistente.
    inconsistent_result = oracle.solve(
        clauses=all_clauses,
        assumptions=belief_encoder.assumptions,
    )

    assert not inconsistent_result.satisfiable
    assert inconsistent_result.unsat_core is not None

    ia_belief_id = "keep::IA::SEG_08::S101"
    ia_selector = belief_encoder.selector_for(ia_belief_id)

    assert ia_selector in inconsistent_result.unsat_core

    # Removemos apenas a obrigação de preservar IA em sua
    # alocação original.
    revised_assumptions = tuple(
        selector
        for selector in belief_encoder.assumptions
        if selector != ia_selector
    )

    revised_result = oracle.solve(
        clauses=all_clauses,
        assumptions=revised_assumptions,
    )

    assert revised_result.satisfiable
    assert revised_result.model is not None

    revised_solution = TimetableDecoder(
        variable_map
    ).decode(revised_result.model)

    original_by_course = {
        assignment.course_id: assignment
        for assignment in original_solution.assignments
    }

    revised_by_course = {
        assignment.course_id: assignment
        for assignment in revised_solution.assignments
    }

    assert set(revised_by_course) == set(original_by_course)

    changed_courses = {
        course_id
        for course_id in original_by_course
        if revised_by_course[course_id]
        != original_by_course[course_id]
    }

    assert changed_courses == {"IA"}

    assert revised_by_course["GRAFOS"] == Assignment(
        course_id="GRAFOS",
        timeslot_id="SEG_10",
        room_id="S102",
    )

    assert revised_by_course["LOGICA"] == Assignment(
        course_id="LOGICA",
        timeslot_id="TER_08",
        room_id="S101",
    )

    assert all(
        not (
            assignment.room_id == "S101"
            and assignment.timeslot_id == "SEG_08"
        )
        for assignment in revised_solution.assignments
    )