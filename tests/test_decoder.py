from timetable_revision.domain.instance import TimetableInstance
from timetable_revision.domain.models import Assignment
from timetable_revision.encoding.decoder import TimetableDecoder
from timetable_revision.encoding.variables import VariableMap


def test_decodes_positive_assignment_variables(
    small_instance: TimetableInstance,
) -> None:
    variable_map = VariableMap(small_instance)
    decoder = TimetableDecoder(variable_map)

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

    model = [
        ia,
        grafos,
        logica,
    ]

    solution = decoder.decode(model)

    assert solution.assignments == (
        Assignment(
            course_id="IA",
            timeslot_id="SEG_08",
            room_id="S101",
        ),
        Assignment(
            course_id="GRAFOS",
            timeslot_id="SEG_10",
            room_id="S102",
        ),
        Assignment(
            course_id="LOGICA",
            timeslot_id="TER_08",
            room_id="S101",
        ),
    )


def test_ignores_negative_literals(
    small_instance: TimetableInstance,
) -> None:
    variable_map = VariableMap(small_instance)
    decoder = TimetableDecoder(variable_map)

    selected = variable_map.get(
        course_id="IA",
        timeslot_id="SEG_08",
        room_id="S101",
    )

    not_selected = variable_map.get(
        course_id="IA",
        timeslot_id="SEG_08",
        room_id="S102",
    )

    solution = decoder.decode(
        [
            selected,
            -not_selected,
        ]
    )

    assert solution.assignments == (
        Assignment(
            course_id="IA",
            timeslot_id="SEG_08",
            room_id="S101",
        ),
    )


def test_ignores_positive_variables_not_used_for_assignments(
    small_instance: TimetableInstance,
) -> None:
    variable_map = VariableMap(small_instance)
    decoder = TimetableDecoder(variable_map)

    assignment_variable = variable_map.get(
        course_id="IA",
        timeslot_id="SEG_08",
        room_id="S101",
    )

    auxiliary_variable = len(variable_map) + 1

    solution = decoder.decode(
        [
            assignment_variable,
            auxiliary_variable,
        ]
    )

    assert solution.assignments == (
        Assignment(
            course_id="IA",
            timeslot_id="SEG_08",
            room_id="S101",
        ),
    )

from timetable_revision.encoding.constraints import HardConstraintEncoder
from timetable_revision.sat.pysat_oracle import PySATOracle


def test_solves_and_decodes_complete_timetable(
    small_instance: TimetableInstance,
) -> None:
    variable_map = VariableMap(small_instance)

    hard_clauses = HardConstraintEncoder(
        instance=small_instance,
        variable_map=variable_map,
    ).encode()

    oracle = PySATOracle()
    result = oracle.solve(hard_clauses)

    assert result.satisfiable
    assert result.model is not None

    decoder = TimetableDecoder(variable_map)
    solution = decoder.decode(result.model)

    assert len(solution.assignments) == len(
        small_instance.courses
    )

    assigned_course_ids = {
        assignment.course_id
        for assignment in solution.assignments
    }

    expected_course_ids = {
        course.id
        for course in small_instance.courses
    }

    assert assigned_course_ids == expected_course_ids