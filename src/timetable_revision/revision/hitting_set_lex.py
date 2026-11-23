
"""Busca exata de incisao com prioridade lexicografica.

Objetivo: minimizar (numero de crencas removidas,
crencas temporais removidas).

Nao usa MaxSAT.
"""

from collections.abc import Sequence
from functools import lru_cache


def minimum_lexicographic_hitting_set(
    universe: Sequence[int],
    conflict_sets: Sequence[Sequence[int]],
    time_selectors: Sequence[int],
) -> tuple[int, ...]:
    """Encontra a menor incisao; nos empates, remove menos horarios.

    O terceiro criterio e a ordem dos elementos no universo, apenas
    para tornar o desempate remanescente deterministico.
    """
    elements = tuple(dict.fromkeys(universe))
    available = set(elements)
    times = set(time_selectors)

    if not times <= available:
        raise ValueError(
            "Seletores de horario fora do universo: "
            f"{sorted(times - available)}"
        )

    rank = {
        element: index
        for index, element in enumerate(elements)
    }

    conflicts = []

    for conflict in conflict_sets:
        normalized = frozenset(
            set(conflict) & available
        )

        if not normalized:
            raise ValueError(
                "Conflito vazio ou sem seletores presentes no universo."
            )

        conflicts.append(normalized)

    if not conflicts:
        return ()

    def conflict_key(conflict: frozenset[int]):
        return (
            len(conflict),
            tuple(sorted(rank[x] for x in conflict)),
        )

    # Atingir A tambem atinge B quando A e subconjunto de B.
    minimal_conflicts = []

    for conflict in sorted(
        set(conflicts),
        key=conflict_key,
    ):
        if not any(
            previous <= conflict
            for previous in minimal_conflicts
        ):
            minimal_conflicts.append(conflict)

    def ordered(
        elements_set: frozenset[int],
    ) -> tuple[int, ...]:
        return tuple(
            x for x in elements
            if x in elements_set
        )

    def solution_key(
        solution: tuple[int, ...],
    ):
        return (
            len(solution),
            sum(x in times for x in solution),
            tuple(rank[x] for x in solution),
        )

    @lru_cache(maxsize=None)
    def solve(
        remaining: frozenset[frozenset[int]],
    ) -> tuple[int, ...]:
        if not remaining:
            return ()

        conflict = min(
            remaining,
            key=conflict_key,
        )

        best = None

        for element in sorted(
            conflict,
            key=rank.__getitem__,
        ):
            rest = frozenset(
                other
                for other in remaining
                if element not in other
            )

            suffix = solve(rest)

            candidate = ordered(
                frozenset(suffix) | {element}
            )

            if (
                best is None
                or solution_key(candidate)
                < solution_key(best)
            ):
                best = candidate

        if best is None:
            raise RuntimeError(
                "Nao foi encontrada incisao para os conflitos."
            )

        return best

    return solve(
        frozenset(minimal_conflicts)
    )
