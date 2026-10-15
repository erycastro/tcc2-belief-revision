from collections.abc import Sequence
from itertools import combinations


def minimum_hitting_set(
    universe: Sequence[int],
    conflict_sets: Sequence[Sequence[int]],
) -> tuple[int, ...]:
    """
    Encontra um hitting set de cardinalidade mínima.

    Um hitting set é um subconjunto que possui pelo
    menos um elemento em comum com cada conjunto
    conflitante.

    A busca continua sendo exata:
    testamos candidatos em ordem crescente de
    cardinalidade e retornamos o primeiro que
    intercepta todos os conflitos.

    Otimização:
    apenas elementos que aparecem em pelo menos
    um conjunto conflitante precisam ser considerados.

    Isso segue diretamente a definição da função
    de incisão do operador Kernel: a incisão deve
    pertencer à união dos kernels.

    Em caso de empate, mantém-se a ordem relativa
    dos elementos no universo original.
    """

    # Remove duplicatas do universo preservando
    # a ordem original.
    normalized_universe = tuple(
        dict.fromkeys(universe)
    )

    # Normaliza cada kernel/conjunto conflitante.
    normalized_conflicts = tuple(
        frozenset(conflict_set)
        for conflict_set in conflict_sets
    )

    # Sem conflitos, não é necessário remover
    # nenhuma crença.
    if not normalized_conflicts:
        return ()

    # Um conjunto conflitante vazio não pode ser
    # atingido por nenhum hitting set.
    if any(
        not conflict_set
        for conflict_set in normalized_conflicts
    ):
        raise ValueError(
            "Não existe hitting set para um "
            "conjunto conflitante vazio."
        )

    # -------------------------------------------------
    # OTIMIZAÇÃO
    # -------------------------------------------------
    #
    # A função de incisão só precisa escolher
    # elementos que pertencem a algum kernel.
    #
    # Se uma crença não aparece em nenhum kernel,
    # removê-la não ajuda a atingir conflito algum.
    #
    # Portanto, restringimos o universo à união
    # dos conjuntos conflitantes.
    # -------------------------------------------------

    conflict_union = set().union(
        *normalized_conflicts
    )

    relevant_universe = tuple(
        element
        for element in normalized_universe
        if element in conflict_union
    )

    # Verificação defensiva:
    # todo conflito precisa possuir pelo menos
    # um elemento disponível no universo.
    for conflict_set in normalized_conflicts:
        if not conflict_set.intersection(
            relevant_universe
        ):
            raise ValueError(
                "Não foi possível encontrar um "
                "hitting set: existe um conflito "
                "sem elementos presentes no universo."
            )

    # -------------------------------------------------
    # BUSCA EXATA
    # -------------------------------------------------
    #
    # A lógica original permanece:
    #
    # tamanho 1
    # tamanho 2
    # tamanho 3
    # ...
    #
    # Assim que encontramos um candidato que
    # atinge todos os kernels, sabemos que sua
    # cardinalidade é mínima.
    # -------------------------------------------------

    for size in range(
        1,
        len(relevant_universe) + 1,
    ):
        for candidate in combinations(
            relevant_universe,
            size,
        ):
            candidate_set = set(
                candidate
            )

            hits_every_conflict = all(
                candidate_set.intersection(
                    conflict_set
                )
                for conflict_set
                in normalized_conflicts
            )

            if hits_every_conflict:
                return candidate

    raise ValueError(
        "Não foi possível encontrar um "
        "hitting set para os conflitos."
    )