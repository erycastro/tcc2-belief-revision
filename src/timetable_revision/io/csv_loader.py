import csv
from pathlib import Path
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