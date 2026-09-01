from dataclasses import dataclass

from .models import Course, Professor, Room, Timeslot


@dataclass(frozen=True)
class TimetableInstance:
    """Dados que definem uma instância do problema de timetabling."""

    courses: tuple[Course, ...]
    professors: tuple[Professor, ...]
    rooms: tuple[Room, ...]
    timeslots: tuple[Timeslot, ...]