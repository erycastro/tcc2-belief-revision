import csv
from pathlib import Path

from timetable_revision.domain.instance import TimetableInstance
from timetable_revision.domain.solution import TimetableSolution


def write_timetable_csv(
    solution: TimetableSolution,
    instance: TimetableInstance,
    path: str | Path,
) -> None:
    path = Path(path)

    courses = {
        course.id: course
        for course in instance.courses
    }

    professors = {
        professor.id: professor
        for professor in instance.professors
    }

    # Mapa:
    # (horario_id, sala_id) -> conteúdo que aparecerá na célula
    allocation_by_slot_room = {}

    for assignment in solution.assignments:
        course = courses[assignment.course_id]
        professor = professors[course.professor_id]

        allocation_by_slot_room[
            (assignment.timeslot_id, assignment.room_id)
        ] = f"{course.name} ({professor.name})"

    with open(
        path,
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        writer = csv.writer(
            file,
            delimiter=";",
        )

        # Cabeçalho
        writer.writerow(
            [
                "Dia",
                "Horário",
                *[room.id for room in instance.rooms],
            ]
        )

        # Uma linha por horário
        for timeslot in instance.timeslots:
            row = [
                timeslot.day,
                timeslot.period,
            ]

            for room in instance.rooms:
                content = allocation_by_slot_room.get(
                    (timeslot.id, room.id),
                    "",
                )

                row.append(content)

            writer.writerow(row)