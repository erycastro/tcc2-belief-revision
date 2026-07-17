from timetable_revision.domain.instance import TimetableInstance
from timetable_revision.encoding.constraints import HardConstraintEncoder
from timetable_revision.encoding.variables import VariableMap

def create_encoder(
    small_instance: TimetableInstance,
) -> tuple[HardConstraintEncoder, VariableMap]:
    variable_map = VariableMap(small_instance)

    encoder = HardConstraintEncoder(
        instance=small_instance,
        variable_map=variable_map,
    )

    return encoder, variable_map

def test_requires_each_course_to_have_an_assignment(
    small_instance: TimetableInstance,
) -> None:
    encoder, variable_map = create_encoder(small_instance)

    clauses = encoder.encode()

    ia_variables = [
        variable_map.get(
            course_id="IA",
            timeslot_id=timeslot.id,
            room_id=room.id,
        )
        for timeslot in small_instance.timeslots
        for room in small_instance.rooms
    ]

    assert ia_variables in clauses


def test_prevents_course_from_having_two_assignments(
    small_instance: TimetableInstance,
) -> None:
    encoder, variable_map = create_encoder(small_instance)

    clauses = encoder.encode()

    first_assignment = variable_map.get(
        course_id="IA",
        timeslot_id="SEG_08",
        room_id="S101",
    )

    second_assignment = variable_map.get(
        course_id="IA",
        timeslot_id="SEG_10",
        room_id="S101",
    )

    assert [-first_assignment, -second_assignment] in clauses


def test_prevents_two_courses_from_using_same_room_at_same_time(
    small_instance: TimetableInstance,
) -> None:
    encoder, variable_map = create_encoder(small_instance)

    clauses = encoder.encode()

    ia_assignment = variable_map.get(
        course_id="IA",
        timeslot_id="SEG_08",
        room_id="S101",
    )

    grafos_assignment = variable_map.get(
        course_id="GRAFOS",
        timeslot_id="SEG_08",
        room_id="S101",
    )

    assert [-ia_assignment, -grafos_assignment] in clauses


def test_prevents_professor_conflict_in_different_rooms(
    small_instance: TimetableInstance,
) -> None:
    encoder, variable_map = create_encoder(small_instance)

    clauses = encoder.encode()

    # IA e LOGICA pertencem ao professor P1.
    ia_assignment = variable_map.get(
        course_id="IA",
        timeslot_id="SEG_08",
        room_id="S101",
    )

    logica_assignment = variable_map.get(
        course_id="LOGICA",
        timeslot_id="SEG_08",
        room_id="S102",
    )

    assert [-ia_assignment, -logica_assignment] in clauses


def test_prevents_assignment_to_room_with_insufficient_capacity(
    small_instance: TimetableInstance,
) -> None:
    encoder, variable_map = create_encoder(small_instance)

    clauses = encoder.encode()

    # IA possui 30 alunos e S102 possui capacidade para 25.
    invalid_assignment = variable_map.get(
        course_id="IA",
        timeslot_id="SEG_08",
        room_id="S102",
    )

    assert [-invalid_assignment] in clauses


def test_allows_assignment_when_room_has_exact_capacity(
    small_instance: TimetableInstance,
) -> None:
    encoder, variable_map = create_encoder(small_instance)

    clauses = encoder.encode()

    # GRAFOS possui 25 alunos e S102 possui capacidade para 25.
    valid_assignment = variable_map.get(
        course_id="GRAFOS",
        timeslot_id="SEG_10",
        room_id="S102",
    )

    assert [-valid_assignment] not in clauses