from tests.support.synthetic_timetable.domain.instance import TimetableInstance
from tests.support.synthetic_timetable.domain.solution import TimetableSolution
from tests.support.synthetic_timetable.encoding.constraints import HardConstraintEncoder
from tests.support.synthetic_timetable.encoding.variables import VariableMap
from timetable_revision.sat.pysat_oracle import PySATOracle


def test_solves_satisfiable_formula() -> None:
    oracle = PySATOracle()

    clauses = [
        [1],
        [-1, 2],
    ]

    result = oracle.solve(clauses)

    assert result.satisfiable
    assert result.model is not None
    assert 1 in result.model
    assert 2 in result.model
    assert result.unsat_core is None


def test_detects_unsatisfiable_formula() -> None:
    oracle = PySATOracle()

    clauses = [
        [1],
        [-1],
    ]

    result = oracle.solve(clauses)

    assert not result.satisfiable
    assert result.model is None


def test_returns_unsat_core_for_assumptions() -> None:
    oracle = PySATOracle()

    clauses = [
        [1, 2],
        [-1, 2],
    ]

    result = oracle.solve(
        clauses=clauses,
        assumptions=[-2],
    )

    assert not result.satisfiable
    assert result.unsat_core is not None
    assert -2 in result.unsat_core


def test_hard_constraints_accept_original_solution(
    small_instance: TimetableInstance,
    original_solution: TimetableSolution,
) -> None:
    variable_map = VariableMap(small_instance)

    hard_clauses = HardConstraintEncoder(
        instance=small_instance,
        variable_map=variable_map,
    ).encode()

    original_assignment_clauses = [
        [
            variable_map.get(
                course_id=assignment.course_id,
                timeslot_id=assignment.timeslot_id,
                room_id=assignment.room_id,
            )
        ]
        for assignment in original_solution.assignments
    ]

    oracle = PySATOracle()

    result = oracle.solve(
        hard_clauses + original_assignment_clauses
    )

    assert result.satisfiable
    assert result.model is not None


def test_rejects_assignment_to_room_without_capacity(
    small_instance: TimetableInstance,
) -> None:
    variable_map = VariableMap(small_instance)

    hard_clauses = HardConstraintEncoder(
        instance=small_instance,
        variable_map=variable_map,
    ).encode()

    invalid_assignment = variable_map.get(
        course_id="IA",
        timeslot_id="SEG_08",
        room_id="S102",
    )

    oracle = PySATOracle()

    result = oracle.solve(
        hard_clauses + [[invalid_assignment]]
    )

    assert not result.satisfiable
    assert result.model is None