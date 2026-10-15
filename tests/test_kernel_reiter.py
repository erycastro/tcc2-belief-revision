from timetable_revision.revision.kernel_reiter import (
    ReiterKernelFinder,
)
from timetable_revision.sat.pysat_oracle import (
    PySATOracle,
)


def normalize(kernels):
    return {
        frozenset(kernel)
        for kernel in kernels
    }


def test_finds_no_kernel_when_consistent():
    finder = ReiterKernelFinder(
        PySATOracle()
    )

    clauses = [
        [-1, 3],
        [-2, 4],
    ]

    kernels = finder.find_all(
        clauses=clauses,
        selectors=(1, 2),
    )

    assert kernels == ()


def test_finds_single_kernel():
    finder = ReiterKernelFinder(
        PySATOracle()
    )

    # 1 e 2 não podem coexistir.
    clauses = [
        [-1, -2],
    ]

    kernels = finder.find_all(
        clauses=clauses,
        selectors=(1, 2, 3),
    )

    assert normalize(kernels) == {
        frozenset(
            {1, 2}
        )
    }


def test_finds_overlapping_kernels():
    finder = ReiterKernelFinder(
        PySATOracle()
    )

    # Dois conflitos minimais:
    #
    # {1, 2}
    # {2, 3}
    clauses = [
        [-1, -2],
        [-2, -3],
    ]

    kernels = finder.find_all(
        clauses=clauses,
        selectors=(1, 2, 3),
    )

    assert normalize(kernels) == {
        frozenset(
            {1, 2}
        ),
        frozenset(
            {2, 3}
        ),
    }


def test_finds_disjoint_kernels():
    finder = ReiterKernelFinder(
        PySATOracle()
    )

    # Dois conflitos independentes:
    #
    # {1, 2}
    # {3, 4}
    clauses = [
        [-1, -2],
        [-3, -4],
    ]

    kernels = finder.find_all(
        clauses=clauses,
        selectors=(
            1,
            2,
            3,
            4,
        ),
    )

    assert normalize(kernels) == {
        frozenset(
            {1, 2}
        ),
        frozenset(
            {3, 4}
        ),
    }