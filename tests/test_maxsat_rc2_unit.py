
"""Testes unitarios do operador MaxSAT/RC2."""

from types import SimpleNamespace

import pytest

from timetable_revision.revision.base import (
    UnrevisableBeliefBaseError,
)

from timetable_revision.revision.maxsat_rc2 import (
    RC2MaxSATRevision,
)


def test_preserva_todas_as_crencas_consistentes():

    clauses = [
        [-3, 1],
        [-4, 2],
    ]

    encoder = SimpleNamespace(
        assumptions=(3, 4)
    )

    result = RC2MaxSATRevision().revise(
        clauses,
        encoder,
    )

    assert result.optimal_cost == 0
    assert set(result.retained_selectors) == {3, 4}
    assert result.relaxed_selectors == ()


def test_relaxa_exatamente_uma_crenca():

    clauses = [
        [-3, 1],
        [-4, 2],
        [-1, -2],
    ]

    encoder = SimpleNamespace(
        assumptions=(3, 4)
    )

    result = RC2MaxSATRevision().revise(
        clauses,
        encoder,
    )

    assert result.optimal_cost == 1
    assert len(result.retained_selectors) == 1
    assert len(result.relaxed_selectors) == 1


def test_encontra_minimo_com_dois_conflitos():

    clauses = [
        [-5, 1],
        [-6, 2],
        [-7, 3],
        [-8, 4],
        [-1, -2],
        [-3, -4],
    ]

    encoder = SimpleNamespace(
        assumptions=(5, 6, 7, 8)
    )

    result = RC2MaxSATRevision().revise(
        clauses,
        encoder,
    )

    assert result.optimal_cost == 2
    assert len(result.relaxed_selectors) == 2
    assert len(result.retained_selectors) == 2


def test_detecta_restricoes_duras_inconsistentes():

    clauses = [
        [1],
        [-1],
    ]

    encoder = SimpleNamespace(
        assumptions=(2,)
    )

    with pytest.raises(UnrevisableBeliefBaseError):
        RC2MaxSATRevision().revise(
            clauses,
            encoder,
        )
