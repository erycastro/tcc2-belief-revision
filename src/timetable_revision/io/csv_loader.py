import csv
from pathlib import Path
from timetable_revision.domain.models import Assignment
from timetable_revision.domain.solution import TimetableSolution
from timetable_revision.domain.instance import TimetableInstance
from timetable_revision.domain.scenario import RevisionScenario
from timetable_revision.domain.perturbations import (
    Perturbation,
    RoomUnavailable,
)
from timetable_revision.domain.models import (
    Course,
    Professor,
    Room,
    Timeslot,
)


def load_professors(path: str | Path) -> tuple[Professor, ...]:
    professors = []

    with open(path, encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            professors.append(
                Professor(
                    id=row["id"],
                    name=row["name"],
                )
            )

    return tuple(professors)


def load_courses(path: str | Path) -> tuple[Course, ...]:
    courses = []

    with open(path, encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            courses.append(
                Course(
                    id=row["id"],
                    name=row["name"],
                    professor_id=row["professor_id"],
                    number_of_students=int(row["number_of_students"]),
                )
            )

    return tuple(courses)


def load_rooms(path: str | Path) -> tuple[Room, ...]:
    rooms = []

    with open(path, encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            rooms.append(
                Room(
                    id=row["id"],
                    capacity=int(row["capacity"]),
                )
            )

    return tuple(rooms)


def load_timeslots(path: str | Path) -> tuple[Timeslot, ...]:
    timeslots = []

    with open(path, encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            timeslots.append(
                Timeslot(
                    id=row["id"],
                    day=row["day"],
                    period=row["period"],
                )
            )

    return tuple(timeslots)

def load_instance(data_dir: str | Path) -> TimetableInstance:
    data_dir = Path(data_dir)

    return TimetableInstance(
        courses=load_courses(data_dir / "disciplinas.csv"),
        professors=load_professors(data_dir / "professores.csv"),
        rooms=load_rooms(data_dir / "salas.csv"),
        timeslots=load_timeslots(data_dir / "horarios.csv"),
    )

def load_solution(path: str | Path) -> TimetableSolution:
    assignments = []

    with open(path, encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            assignments.append(
                Assignment(
                    course_id=row["disciplina_id"],
                    timeslot_id=row["horario_id"],
                    room_id=row["sala_id"],
                )
            )

    return TimetableSolution(
        assignments=tuple(assignments)
    )

def load_perturbations(path: str | Path) -> tuple[Perturbation, ...]:
    perturbations = []

    with open(path, encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            perturbation_type = row["tipo"]

            if perturbation_type == "sala_indisponivel":
                perturbations.append(
                    RoomUnavailable(
                        room_id=row["sala_id"],
                        timeslot_id=row["horario_id"],
                    )
                )
            else:
                raise ValueError(
                    f"Tipo de perturbação desconhecido: {perturbation_type}"
                )

    return tuple(perturbations)

def load_scenario(data_dir: str | Path) -> RevisionScenario:
    data_dir = Path(data_dir)

    return RevisionScenario(
        instance=load_instance(data_dir),
        original_solution=load_solution(
            data_dir / "grade_original.csv"
        ),
        perturbations=load_perturbations(
            data_dir / "perturbacoes.csv"
        ),
    )
