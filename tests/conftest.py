import pytest
from tests.support.synthetic_timetable.domain.instance import TimetableInstance
from tests.support.synthetic_timetable.domain.models import (
    Assignment,
    Course,
    Professor,
    Room,
    Timeslot,
)
from tests.support.synthetic_timetable.domain.solution import TimetableSolution

@pytest.fixture
def small_instance() -> TimetableInstance:
    """Instância sintética mínima usada nos testes iniciais."""

    courses = (
        Course(
            id="IA",
            name="Inteligência Artificial",
            professor_id="P1",
            number_of_students=30,
        ),
        Course(
            id="GRAFOS",
            name="Teoria dos Grafos",
            professor_id="P2",
            number_of_students=25,
        ),
        Course(
            id="LOGICA",
            name="Lógica",
            professor_id="P1",
            number_of_students=20,
        ),
    )

    professors = (
        Professor(
            id="P1",
            name="Paulo"
        ),
        Professor(
            id="P2",
            name="Atílio"
        ),
    )

    rooms = (
        Room(
            id="S101",
            capacity=40,
        ),
        Room(
            id="S102",
            capacity=25,
        ),
    )

    timeslots = (
        Timeslot(
            id="SEG_08",
            day="segunda-feira",
            period="08:00",
        ),
        Timeslot(
            id="SEG_10",
            day="segunda-feira",
            period="10:00",
        ),
        Timeslot(
            id="TER_08",
            day="terça-feira",
            period="08:00",
        ),
    )

    return TimetableInstance(
        courses=courses,
        professors=professors,
        rooms=rooms,
        timeslots=timeslots,
    )


@pytest.fixture
def original_solution() -> TimetableSolution:
    """Solução original válida para a instância sintética."""

    assignments = (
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

    return TimetableSolution(assignments=assignments)