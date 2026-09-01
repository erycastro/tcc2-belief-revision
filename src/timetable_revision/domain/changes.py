from dataclasses import dataclass


@dataclass(frozen=True)
class AssignmentChange:
    course_id: str

    old_timeslot_id: str
    old_room_id: str

    new_timeslot_id: str
    new_room_id: str