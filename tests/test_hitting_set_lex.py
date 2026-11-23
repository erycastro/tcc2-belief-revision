
"""Testes da minimizacao lexicografica exata do hitting set."""

from itertools import combinations
from random import Random

import pytest

from timetable_revision.revision.hitting_set_lex import (
    minimum_lexicographic_hitting_set,
)


def test_desempate_remove_sala_em_vez_de_horario():
    result = minimum_lexicographic_hitting_set(
        universe=(3, 4),
        conflict_sets=((3, 4),),
        time_selectors=(3,),
    )
    assert result == (4,)


def test_hd_precede_preservacao_temporal():
    result = minimum_lexicographic_hitting_set(
        universe=(5, 6, 7),
        conflict_sets=((5, 6), (5, 7)),
        time_selectors=(5,),
    )
    assert result == (5,)


def test_busca_global_nao_e_desempate_guloso():
    result = minimum_lexicographic_hitting_set(
        universe=(1, 2, 3),
        conflict_sets=((1, 2), (2, 3), (1, 3)),
        time_selectors=(1, 2),
    )
    assert result == (1, 3)


def test_validacoes_e_conjunto_vazio():
    assert minimum_lexicographic_hitting_set(
        universe=(1, 2),
        conflict_sets=(),
        time_selectors=(1,),
    ) == ()

    with pytest.raises(
        ValueError,
        match="fora do universo",
    ):
        minimum_lexicographic_hitting_set(
            universe=(1, 2),
            conflict_sets=((1,),),
            time_selectors=(99,),
        )

    with pytest.raises(
        ValueError,
        match="Conflito vazio",
    ):
        minimum_lexicographic_hitting_set(
            universe=(1, 2),
            conflict_sets=((99,),),
            time_selectors=(1,),
        )


def test_coincide_com_forca_bruta_em_instancias_pequenas():
    rng = Random(2026)
    universe = tuple(range(1, 7))
    rank = {
        x: i
        for i, x in enumerate(universe)
    }

    for _ in range(60):
        conflicts = tuple(
            tuple(
                rng.sample(
                    universe,
                    rng.randint(1, 4),
                )
            )
            for _ in range(rng.randint(0, 7))
        )

        times = frozenset(
            rng.sample(
                universe,
                rng.randint(0, 6),
            )
        )

        valid = (
            subset
            for size in range(len(universe) + 1)
            for subset in combinations(
                universe,
                size,
            )
            if all(
                set(subset).intersection(c)
                for c in conflicts
            )
        )

        expected = min(
            valid,
            key=lambda candidate: (
                len(candidate),
                sum(
                    x in times
                    for x in candidate
                ),
                tuple(
                    rank[x]
                    for x in candidate
                ),
            ),
        )

        actual = minimum_lexicographic_hitting_set(
            universe=universe,
            conflict_sets=conflicts,
            time_selectors=tuple(times),
        )

        assert actual == expected
