from pathlib import Path
from timetable_revision.io.csv_loader import (
    load_courses,
    load_professors,
    load_rooms,
    load_timeslots,
)


DATA_DIR = Path("data/synthetic")


def test_loads_professors_from_csv():
    professors = load_professors(DATA_DIR / "professores.csv")

    assert len(professors) == 2

    assert professors[0].id == "P1"
    assert professors[0].name == "Paulo"

    assert professors[1].id == "P2"
    assert professors[1].name == "Atilio"


def test_loads_courses_from_csv():
    courses = load_courses(DATA_DIR / "disciplinas.csv")

    assert len(courses) == 3

    ia = courses[0]

    assert ia.id == "IA"
    assert ia.name == "Inteligência Artificial"
    assert ia.professor_id == "P1"
    assert ia.number_of_students == 30


def test_course_student_count_is_integer():
    courses = load_courses(DATA_DIR / "disciplinas.csv")

    assert isinstance(courses[0].number_of_students, int)