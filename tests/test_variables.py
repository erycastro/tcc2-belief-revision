import pytest
from timetable_revision.domain.instance import TimetableInstance
from timetable_revision.domain.models import Assignment
from timetable_revision.encoding.variables import VariableMap


def test_creates_one_variable_for_each_possible_assignment(
    small_instance: TimetableInstance,
) -> None:
    variable_map = VariableMap(small_instance)

    expected_number_of_variables = (
        len(small_instance.courses)
        * len(small_instance.timeslots)
        * len(small_instance.rooms)
    )

    assert len(variable_map) == expected_number_of_variables
    assert len(variable_map) == 18


def test_returns_variable_for_assignment(
    small_instance: TimetableInstance,
) -> None:
    variable_map = VariableMap(small_instance)

    variable = variable_map.get(
        course_id="IA",
        timeslot_id="SEG_08",
        room_id="S101",
    )

    assert isinstance(variable, int)
    assert variable > 0


def test_decodes_variable_back_to_assignment(
    small_instance: TimetableInstance,
) -> None:
    variable_map = VariableMap(small_instance)

    variable = variable_map.get(
        course_id="GRAFOS",
        timeslot_id="SEG_10",
        room_id="S102",
    )

    assignment = variable_map.decode(variable)

    assert assignment == Assignment(
        course_id="GRAFOS",
        timeslot_id="SEG_10",
        room_id="S102",
    )


def test_decodes_negative_literal(
    small_instance: TimetableInstance,
) -> None:
    variable_map = VariableMap(small_instance)

    variable = variable_map.get(
        course_id="LOGICA",
        timeslot_id="TER_08",
        room_id="S101",
    )

    assignment = variable_map.decode(-variable)

    assert assignment == Assignment(
        course_id="LOGICA",
        timeslot_id="TER_08",
        room_id="S101",
    )


def test_raises_error_for_unknown_assignment(
    small_instance: TimetableInstance,
) -> None:
    variable_map = VariableMap(small_instance)

    with pytest.raises(KeyError):
        variable_map.get(
            course_id="DISCIPLINA_INEXISTENTE",
            timeslot_id="SEG_08",
            room_id="S101",
        )