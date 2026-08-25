from collections.abc import Sequence
from itertools import combinations


def minimum_hitting_set(
    universe: Sequence[int],
    conflict_sets: Sequence[Sequence[int]],
) -> tuple[int, ...]:
    """
    Encontra um hitting set de cardinalidade mínima.

    Um hitting set é um subconjunto do universo que possui
    pelo menos um elemento em comum com cada conjunto conflitante.

    Em caso de empate, retorna a primeira solução encontrada
    conforme a ordem dos elementos no universo.
    """

    normalized_universe = tuple(dict.fromkeys(universe))

    normalized_conflicts = tuple(
        frozenset(conflict_set)
        for conflict_set in conflict_sets
    )

    if not normalized_conflicts:
        return ()

    if any(
        not conflict_set
        for conflict_set in normalized_conflicts
    ):
        raise ValueError(
            "Não existe hitting set para um conjunto conflitante vazio."
        )

    for size in range(1, len(normalized_universe) + 1):
        for candidate in combinations(
            normalized_universe,
            size,
        ):
            candidate_set = set(candidate)

            hits_every_conflict = all(
                candidate_set.intersection(conflict_set)
                for conflict_set in normalized_conflicts
            )

            if hits_every_conflict:
                return candidate

    raise ValueError(
        "Não foi possível encontrar um hitting set para os conflitos."
    )