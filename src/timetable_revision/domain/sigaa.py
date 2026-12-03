from dataclasses import dataclass


@dataclass(frozen=True)
class Meeting:
    day: str
    start_time: str
    end_time: str
