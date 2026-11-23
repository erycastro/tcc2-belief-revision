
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

    encoder = SimpleNamespace(assumptions=(3, 4))

    result = RC2MaxSATRevision().revise(
        clauses,
        encoder,
    )

    assert result.optimal_cost == 0
    assert set(result.retained_selectors) == {3, 4}
    assert result.relaxed_selectors == ()
    assert result.secondary_optimal_cost is None
    assert result.weighted_cost == 0


def test_relaxa_exatamente_uma_crenca():
    clauses = [
        [-3, 1],
        [-4, 2],
        [-1, -2],
    ]

    encoder = SimpleNamespace(assumptions=(3, 4))

    result = RC2MaxSATRevision().revise(
        clauses,
        encoder,
    )

    assert result.optimal_cost == 1
    assert len(result.retained_selectors) == 1
    assert len(result.relaxed_selectors) == 1
    assert result.weighted_cost == 1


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

    encoder = SimpleNamespace(assumptions=(2,))

    with pytest.raises(UnrevisableBeliefBaseError):
        RC2MaxSATRevision().revise(
            clauses,
            encoder,
        )


def test_lexicografico_prefere_preservar_horario():
    # As duas crencas sao incompatíveis.
    # Relaxar uma delas gera HD = 1.
    #
    # 3 representa horario, 4 representa sala.
    # A solucao desejada preserva 3 e relaxa 4.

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
        time_selectors=(3,),
    )

    assert result.optimal_cost == 1
    assert result.secondary_optimal_cost == 0
    assert result.relaxed_selectors == (4,)
    assert result.weighted_cost == 2


def test_lexicografico_nao_sacrifica_hd():
    # Ha duas possibilidades principais:
    #
    # A: relaxar horario 5.
    #    HD = 1, horarios = 1.
    #
    # B: preservar horario 5 e relaxar
    #    as duas crencas de sala 6 e 7.
    #    HD = 2, horarios = 0.
    #
    # A deve vencer, pois HD tem prioridade.

    clauses = [
        [-5, 1],
        [-6, 2],
        [-7, 3],
        [-1, -2],
        [-1, -3],
    ]

    encoder = SimpleNamespace(
        assumptions=(5, 6, 7)
    )

    result = RC2MaxSATRevision().revise(
        clauses,
        encoder,
        time_selectors=(5,),
    )

    assert result.optimal_cost == 1
    assert result.secondary_optimal_cost == 1
    assert result.relaxed_selectors == (5,)
    assert result.weighted_cost == 3


def test_lexicografico_rejeita_seletor_desconhecido():
    clauses = [
        [-3, 1],
    ]

    encoder = SimpleNamespace(
        assumptions=(3,)
    )

    with pytest.raises(
        ValueError,
        match="desconhecidos",
    ):
        RC2MaxSATRevision().revise(
            clauses,
            encoder,
            time_selectors=(99,),
        )


def test_lexicografico_rejeita_seletores_duplicados():
    clauses = [
        [-3, 1],
    ]

    encoder = SimpleNamespace(
        assumptions=(3,)
    )

    with pytest.raises(
        ValueError,
        match="duplicados",
    ):
        RC2MaxSATRevision().revise(
            clauses,
            encoder,
            time_selectors=(3, 3),
        )
