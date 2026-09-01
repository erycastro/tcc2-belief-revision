from timetable_revision.domain.changes import AssignmentChange
from timetable_revision.domain.solution import TimetableSolution


def compare_solutions(
    original: TimetableSolution,
    revised: TimetableSolution,
) -> tuple[AssignmentChange, ...]:

    original_by_course = {
        assignment.course_id: assignment
        for assignment in original.assignments
    }

    revised_by_course = {
        assignment.course_id: assignment
        for assignment in revised.assignments
    }

    changes = []

    for course_id, old_assignment in original_by_course.items():
        new_assignment = revised_by_course.get(course_id)

        if new_assignment is None:
            continue

        if old_assignment != new_assignment:
            changes.append(
                AssignmentChange(
                    course_id=course_id,
                    old_timeslot_id=old_assignment.timeslot_id,
                    old_room_id=old_assignment.room_id,
                    new_timeslot_id=new_assignment.timeslot_id,
                    new_room_id=new_assignment.room_id,
                )
            )

    return tuple(changes)