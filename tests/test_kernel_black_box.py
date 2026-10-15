from timetable_revision.revision.kernel_black_box import (
    BlackBoxKernelFinder,
)
from timetable_revision.sat.pysat_oracle import (
    PySATOracle,
)


def test_returns_none_when_all_beliefs_are_consistent():
    oracle = PySATOracle()

    finder = BlackBoxKernelFinder(
        oracle
    )

    # Se 1 e 2 são assumidos, ainda existe
    # uma valoração satisfatória.
    clauses = [
        [-1, 3],
        [-2, 4],
    ]

    result = finder.find_one(
        clauses=clauses,
        selectors=(1, 2),
    )

    assert result is None


def test_finds_single_belief_kernel():
    oracle = PySATOracle()

    finder = BlackBoxKernelFinder(
        oracle
    )

    # Ativar 1 implica 3.
    # Mas 3 é proibido.
    #
    # Portanto {1} é inconsistente.
    clauses = [
        [-1, 3],
        [-3],
    ]

    result = finder.find_one(
        clauses=clauses,
        selectors=(1,),
    )

    assert result == (1,)


def test_finds_minimal_kernel():
    oracle = PySATOracle()

    finder = BlackBoxKernelFinder(
        oracle
    )

    # 1 implica 3
    # 2 implica 4
    #
    # 3 e 4 não podem coexistir.
    #
    # Logo:
    # {1}    SAT
    # {2}    SAT
    # {1, 2} UNSAT
    #
    # O kernel é {1, 2}.
    clauses = [
        [-1, 3],
        [-2, 4],
        [-3, -4],
    ]

    result = finder.find_one(
        clauses=clauses,
        selectors=(1, 2),
    )

    assert result is not None
    assert set(result) == {1, 2}


def test_shrink_removes_irrelevant_belief():
    oracle = PySATOracle()

    finder = BlackBoxKernelFinder(
        oracle
    )

    # 1 e 2 juntos causam inconsistência.
    # 5 é completamente irrelevante.
    clauses = [
        [-1, 3],
        [-2, 4],
        [-3, -4],
        [-5, 6],
    ]

    result = finder.find_one(
        clauses=clauses,
        selectors=(5, 1, 2),
    )

    assert result is not None

    assert set(result) == {
        1,
        2,
    }


def test_result_is_inclusion_minimal():
    oracle = PySATOracle()

    finder = BlackBoxKernelFinder(
        oracle
    )

    clauses = [
        [-1, 4],
        [-2, 5],
        [-3, 6],
        [-4, -5],
    ]

    kernel = finder.find_one(
        clauses=clauses,
        selectors=(1, 2, 3),
    )

    assert kernel is not None

    # O kernel encontrado precisa ser UNSAT.
    result = oracle.solve(
        clauses=clauses,
        assumptions=kernel,
    )

    assert not result.satisfiable

    # Mas ao remover qualquer elemento,
    # precisa voltar a ser SAT.
    for selector in kernel:
        reduced = tuple(
            current
            for current in kernel
            if current != selector
        )

        result = oracle.solve(
            clauses=clauses,
            assumptions=reduced,
        )

        assert result.satisfiable