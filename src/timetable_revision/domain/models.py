from dataclasses import dataclass

@dataclass(frozen=True)
class Professor:
    id: str
    nome: str


@dataclass(frozen=True)
class Course:
    id: str
    name: str
    professor_id: str
    number_of_students: int


@dataclass(frozen=True)
class Room:
    id: str
    capacity: int


@dataclass(frozen=True)
class Timeslot:
    id: str
    day: str
    period: str


@dataclass(frozen=True)
class Assignment:
    course_id: str
    timeslot_id: str
    room_id: str