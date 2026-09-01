from timetable_revision.domain.changes import AssignmentChange
from timetable_revision.domain.instance import TimetableInstance


def format_changes(
    changes: tuple[AssignmentChange, ...],
    instance: TimetableInstance,
) -> str:
    if not changes:
        return "Nenhuma alteração foi necessária."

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

    lines = [
        f"Alterações realizadas: {len(changes)}",
        "",
    ]

    for change in changes:
        course = courses[change.course_id]
        professor = professors[course.professor_id]

        old_timeslot = timeslots[change.old_timeslot_id]
        new_timeslot = timeslots[change.new_timeslot_id]

        old_day = old_timeslot.day[:1].upper() + old_timeslot.day[1:]
        new_day = new_timeslot.day[:1].upper() + new_timeslot.day[1:]

        lines.extend(
            [
                f"Disciplina: {course.name}",
                f"Professor: {professor.name}",
                "",
                "Antes:",
                (
                    f"  {old_day} às "
                    f"{old_timeslot.period} — {change.old_room_id}"
                ),
                "",
                "Depois:",
                (
                    f"  {new_day} às "
                    f"{new_timeslot.period} — {change.new_room_id}"
                ),
                "",
            ]
        )

    return "\n".join(lines).rstrip()