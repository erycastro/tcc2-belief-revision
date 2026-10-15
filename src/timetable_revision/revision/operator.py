from typing import Any, Protocol


class RevisionResultLike(Protocol):
    model: tuple[int, ...]


class RevisionOperator(Protocol):
    def revise(
        self,
        clauses: list[list[int]],
        belief_encoder: Any,
    ) -> RevisionResultLike:
        ...