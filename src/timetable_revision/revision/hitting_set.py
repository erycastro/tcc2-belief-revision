from collections.abc import Sequence
from functools import lru_cache


def minimum_hitting_set(
    universe: Sequence[int],
    conflict_sets: Sequence[Sequence[int]],
) -> tuple[int, ...]:
    """
    Encontra um hitting set de cardinalidade mínima.

    A implementação é exata.

    Em vez de enumerar todos os subconjuntos do
    universo em cardinalidade crescente, resolve o
    problema recursivamente:

    1. escolhe um conflito ainda não atingido;
    2. ramifica apenas sobre os elementos desse
       conflito;
    3. remove todos os conflitos atingidos pelo
       elemento escolhido;
    4. memoriza subproblemas já resolvidos.

    Conflitos unitários são resolvidos sem
    ramificação, pois seu único elemento é
    obrigatório.

    Em caso de empate entre hitting sets de mesma
    cardinalidade, preserva-se o mesmo critério
    determinístico da implementação anterior:
    preferência lexicográfica segundo a ordem dos
    elementos no universo original.
    """

    # Remove duplicatas preservando a ordem.
    normalized_universe = tuple(
        dict.fromkeys(universe)
    )

    universe_set = set(
        normalized_universe
    )

    rank = {
        element: index
        for index, element
        in enumerate(
            normalized_universe
        )
    }

    raw_conflicts = tuple(
        frozenset(conflict)
        for conflict in conflict_sets
    )

    if not raw_conflicts:
        return ()

    if any(
        not conflict
        for conflict in raw_conflicts
    ):
        raise ValueError(
            "Não existe hitting set para um "
            "conjunto conflitante vazio."
        )

    # Elementos fora do universo não podem fazer
    # parte da incisão.
    normalized_conflicts = []

    for conflict in raw_conflicts:
        available = frozenset(
            conflict.intersection(
                universe_set
            )
        )

        if not available:
            raise ValueError(
                "Não foi possível encontrar um "
                "hitting set: existe um conflito "
                "sem elementos presentes no universo."
            )

        normalized_conflicts.append(
            available
        )

    # Remove conflitos duplicados.
    unique_conflicts = set(
        normalized_conflicts
    )

    # Se A ⊆ B, basta garantir que A seja atingido:
    # qualquer elemento que atinja A também atinge B.
    #
    # Portanto, B é redundante.
    minimal_conflicts = []

    ordered_conflicts = sorted(
        unique_conflicts,
        key=lambda conflict: (
            len(conflict),
            tuple(
                sorted(
                    rank[element]
                    for element
                    in conflict
                )
            ),
        ),
    )

    for conflict in ordered_conflicts:
        if any(
            existing.issubset(
                conflict
            )
            for existing
            in minimal_conflicts
        ):
            continue

        minimal_conflicts.append(
            conflict
        )

    initial_state = frozenset(
        minimal_conflicts
    )

    def ordered_solution(
        elements: frozenset[int],
    ) -> tuple[int, ...]:
        return tuple(
            element
            for element
            in normalized_universe
            if element in elements
        )

    def solution_key(
        solution: tuple[int, ...],
    ) -> tuple[
        int,
        tuple[int, ...],
    ]:
        return (
            len(solution),
            tuple(
                rank[element]
                for element
                in solution
            ),
        )

    def choose_conflict(
        conflicts: frozenset[
            frozenset[int]
        ],
    ) -> frozenset[int]:
        """
        Escolhe primeiro o conflito com menos
        alternativas.

        Isso faz com que conflitos singleton sejam
        tratados imediatamente.
        """

        return min(
            conflicts,
            key=lambda conflict: (
                len(conflict),
                tuple(
                    sorted(
                        rank[element]
                        for element
                        in conflict
                    )
                ),
            ),
        )

    @lru_cache(
        maxsize=None
    )
    def solve(
        conflicts: frozenset[
            frozenset[int]
        ],
    ) -> tuple[int, ...]:
        if not conflicts:
            return ()

        conflict = choose_conflict(
            conflicts
        )

        best_solution = None

        branch_elements = sorted(
            conflict,
            key=lambda element: (
                rank[element]
            ),
        )

        for element in branch_elements:
            remaining_conflicts = (
                frozenset(
                    other
                    for other
                    in conflicts
                    if element
                    not in other
                )
            )

            suffix = solve(
                remaining_conflicts
            )

            candidate_set = (
                frozenset(
                    suffix
                )
                | {
                    element
                }
            )

            candidate = (
                ordered_solution(
                    candidate_set
                )
            )

            if best_solution is None:
                best_solution = (
                    candidate
                )
                continue

            if (
                solution_key(
                    candidate
                )
                <
                solution_key(
                    best_solution
                )
            ):
                best_solution = (
                    candidate
                )

        if best_solution is None:
            raise ValueError(
                "Não foi possível encontrar um "
                "hitting set para os conflitos."
            )

        return best_solution

    return solve(
        initial_state
    )