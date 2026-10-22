from timetable_revision.revision.kernel_glass_box import (
    GlassBoxKernelFinder,
)
from timetable_revision.revision.kernel_reiter import (
    ReiterKernelFinder,
)
from timetable_revision.sat.pysat_oracle import (
    PySATOracle,
)


def test_pysat_oracle_reuses_solver_for_same_cnf():
    clauses = [
        [1, 2],
    ]

    oracle = PySATOracle()

    try:
        first_result = oracle.solve(
            clauses=clauses,
            assumptions=(-1,),
        )

        assert first_result.satisfiable

        first_solver = oracle._solver

        second_result = oracle.solve(
            clauses=clauses,
            assumptions=(-2,),
        )

        assert second_result.satisfiable
        assert oracle._solver is first_solver

    finally:
        oracle.close()


def test_glass_box_finds_minimal_unsat_core():
    # 1 e 2 não podem ser simultaneamente
    # verdadeiros.
    #
    # O seletor 3 é irrelevante para o conflito.
    clauses = [
        [-1, -2],
    ]

    oracle = PySATOracle()

    try:
        finder = GlassBoxKernelFinder(
            oracle
        )

        kernel = finder.find_one(
            clauses=clauses,
            selectors=(1, 2, 3),
        )

        assert kernel is not None
        assert set(kernel) == {1, 2}

    finally:
        oracle.close()


def test_reiter_glass_box_finds_all_kernels():
    # Kernels minimais:
    #
    # {1, 2}
    # {2, 3}
    clauses = [
        [-1, -2],
        [-2, -3],
    ]

    oracle = PySATOracle()

    try:
        finder = ReiterKernelFinder(
            oracle
        )

        kernels = finder.find_all(
            clauses=clauses,
            selectors=(1, 2, 3),
        )

        normalized = {
            frozenset(kernel)
            for kernel in kernels
        }

        assert normalized == {
            frozenset({1, 2}),
            frozenset({2, 3}),
        }

    finally:
        oracle.close()