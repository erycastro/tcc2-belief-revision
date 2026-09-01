import csv
from pathlib import Path

from timetable_revision.domain.changes import AssignmentChange
from timetable_revision.domain.instance import TimetableInstance


def write_changes_csv(
    changes: tuple[AssignmentChange, ...],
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

    timeslots = {
        timeslot.id: timeslot
        for timeslot in instance.timeslots
    }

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

        writer.writerow(
            [
                "disciplina",
                "professor",
                "dia_anterior",
                "horario_anterior",
                "sala_anterior",
                "dia_novo",
                "horario_novo",
                "sala_nova",
                "tipo_mudanca",
            ]
        )

        for change in changes:
            course = courses[change.course_id]
            professor = professors[course.professor_id]

            old_timeslot = timeslots[change.old_timeslot_id]
            new_timeslot = timeslots[change.new_timeslot_id]

            if (
                change.old_timeslot_id != change.new_timeslot_id
                and change.old_room_id != change.new_room_id
            ):
                change_type = "Horário e sala"

            elif change.old_timeslot_id != change.new_timeslot_id:
                change_type = "Horário"

            else:
                change_type = "Sala"

            writer.writerow(
                [
                    course.name,
                    professor.name,
                    old_timeslot.day,
                    old_timeslot.period,
                    change.old_room_id,
                    new_timeslot.day,
                    new_timeslot.period,
                    change.new_room_id,
                    change_type,
                ]
            )