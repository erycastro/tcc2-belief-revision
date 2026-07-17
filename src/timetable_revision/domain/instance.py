from dataclasses import dataclass
from .models import Course, Room, Timeslot

@dataclass(frozen=True)
class TimetableInstance:
    """Dados que definem uma instância do problema de timetabling."""

    courses: tuple[Course, ...]
    rooms: tuple[Room, ...]
    timeslots: tuple[Timeslot, ...]