from dataclasses import dataclass


@dataclass(frozen=True)
class AllocationChange:
    course_code: str
    section_code: str
    old_professor: str
    new_professor: str
    schedules: tuple[str, ...]