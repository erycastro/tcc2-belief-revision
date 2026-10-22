from dataclasses import dataclass


@dataclass(frozen=True)
class MeetingAllocationChange:
    meeting_index: int
    old_schedule: str
    new_schedule: str
    old_room: str
    new_room: str


@dataclass(frozen=True)
class AllocationChange:
    course_code: str
    section_code: str
    old_professor: str
    new_professor: str
    schedules: tuple[str, ...]
    meeting_changes: tuple[
        MeetingAllocationChange,
        ...,
    ] = ()
    course_name: str | None = None