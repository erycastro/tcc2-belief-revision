from dataclasses import dataclass
from typing import TypeAlias


@dataclass(frozen=True)
class RoomUnavailable:
    """Indica que uma sala não pode ser utilizada em determinado horário."""

    room_id: str
    timeslot_id: str


Perturbation: TypeAlias = RoomUnavailable