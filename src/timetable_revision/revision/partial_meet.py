from dataclasses import dataclass


@dataclass(frozen=True)
class PartialMeetRevisionResult:
    """Resultado de uma revisão exata por partial meet."""

    remainders: tuple[tuple[object, ...], ...]
    selected_remainder: tuple[object, ...]
    removed_beliefs: tuple[object, ...]
    retained_beliefs: tuple[object, ...]
    model: tuple[int, ...]
