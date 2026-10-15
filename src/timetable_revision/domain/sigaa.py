from dataclasses import dataclass


@dataclass(frozen=True)
class Meeting:
    day: str
    start_time: str
    end_time: str


@dataclass(frozen=True)
class CourseSection:
    course_code: str
    section_code: str
    professor: str

    meetings: tuple[Meeting, ...]

    enrolled: int
    capacity: int


@dataclass(frozen=True)
class SigaaInput:
    sections: tuple[CourseSection, ...]