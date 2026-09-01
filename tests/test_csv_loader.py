from pathlib import Path
from timetable_revision.io.csv_loader import (
    load_courses,
    load_instance,
    load_professors,
    load_rooms,
    load_timeslots,
    load_solution,
    load_perturbations,
    load_scenario,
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

def test_loads_rooms_from_csv():
    rooms = load_rooms(DATA_DIR / "salas.csv")

    assert len(rooms) == 2

    assert rooms[0].id == "S101"
    assert rooms[0].capacity == 40

    assert rooms[1].id == "S102"
    assert rooms[1].capacity == 25


def test_room_capacity_is_integer():
    rooms = load_rooms(DATA_DIR / "salas.csv")

    assert isinstance(rooms[0].capacity, int)


def test_loads_timeslots_from_csv():
    timeslots = load_timeslots(DATA_DIR / "horarios.csv")

    assert len(timeslots) == 3

    assert timeslots[0].id == "SEG_08"
    assert timeslots[0].day == "Segunda-feira"
    assert timeslots[0].period == "08:00"


def test_loads_second_timeslot_correctly():
    timeslots = load_timeslots(DATA_DIR / "horarios.csv")

    assert timeslots[1].id == "SEG_10"
    assert timeslots[1].day == "Segunda-feira"
    assert timeslots[1].period == "10:00"

def test_loads_complete_timetable_instance():
    instance = load_instance(DATA_DIR)

    assert len(instance.courses) == 3
    assert len(instance.professors) == 2
    assert len(instance.rooms) == 2
    assert len(instance.timeslots) == 3

    assert instance.courses[0].name == "Inteligência Artificial"
    assert instance.professors[0].name == "Paulo"
    assert instance.rooms[0].id == "S101"
    assert instance.timeslots[0].day == "Segunda-feira"

def test_loads_original_solution_from_csv():
    solution = load_solution(DATA_DIR / "grade_original.csv")

    assert len(solution.assignments) == 3


def test_loads_original_assignments_correctly():
    solution = load_solution(DATA_DIR / "grade_original.csv")

    ia = solution.assignments[0]

    assert ia.course_id == "IA"
    assert ia.timeslot_id == "SEG_08"
    assert ia.room_id == "S101"

def test_loads_perturbations_from_csv():
    perturbations = load_perturbations(
        DATA_DIR / "perturbacoes.csv"
    )

    assert len(perturbations) == 1


def test_loads_room_unavailability_correctly():
    perturbations = load_perturbations(
        DATA_DIR / "perturbacoes.csv"
    )

    perturbation = perturbations[0]

    assert perturbation.room_id == "S101"
    assert perturbation.timeslot_id == "SEG_08"

def test_loads_complete_revision_scenario():
    scenario = load_scenario(DATA_DIR)

    assert len(scenario.instance.courses) == 3
    assert len(scenario.instance.professors) == 2
    assert len(scenario.instance.rooms) == 2
    assert len(scenario.instance.timeslots) == 3

    assert len(scenario.original_solution.assignments) == 3
    assert len(scenario.perturbations) == 1

    assert scenario.original_solution.assignments[0].course_id == "IA"
    assert scenario.perturbations[0].room_id == "S101"
    assert scenario.perturbations[0].timeslot_id == "SEG_08"