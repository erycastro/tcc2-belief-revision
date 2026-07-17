from dataclasses import dataclass
from .models import Assignment

@dataclass(frozen=True)
class TimetableSolution:
    """Uma solução de timetabling formada por um conjunto de alocações."""

    assignments: tuple[Assignment, ...]