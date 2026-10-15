from timetable_revision.revision.partial_meet_reiter import (
    ReiterRemainderFinder,
)
from timetable_revision.sat.pysat_oracle import (
    PySATOracle,
)


def as_sets(
    remainders: tuple[tuple[int, ...], ...],
) -> set[frozenset[int]]:
    return {
        frozenset(remainder)
        for remainder in remainders
    }


def test_returns_full_base_when_consistent():
    oracle = PySATOracle()
    finder = ReiterRemainderFinder(oracle)

    clauses = [
        [-1, 10],
        [-2, 20],
    ]

    remainders = finder.find_all(
        clauses=clauses,
        selectors=(1, 2),
    )

    assert as_sets(remainders) == {
        frozenset({1, 2}),
    }


def test_finds_two_remainders_for_single_conflict():
    oracle = PySATOracle()
    finder = ReiterRemainderFinder(oracle)

    clauses = [
        [-1, 10],
        [-2, 20],
        [-3, 30],
        [-10, -20],
    ]

    remainders = finder.find_all(
        clauses=clauses,
        selectors=(1, 2, 3),
    )

    assert as_sets(remainders) == {
        frozenset({1, 3}),
        frozenset({2, 3}),
    }


def test_finds_all_remainders_for_disjoint_conflicts():
    oracle = PySATOracle()
    finder = ReiterRemainderFinder(oracle)

    clauses = [
        [-1, 10],
        [-2, 20],
        [-3, 30],
        [-4, 40],

        # conflito entre 1 e 2
        [-10, -20],

        # conflito entre 3 e 4
        [-30, -40],
    ]

    remainders = finder.find_all(
        clauses=clauses,
        selectors=(1, 2, 3, 4),
    )

    assert as_sets(remainders) == {
        frozenset({1, 3}),
        frozenset({1, 4}),
        frozenset({2, 3}),
        frozenset({2, 4}),
    }


def test_returns_no_remainder_when_background_is_inconsistent():
    oracle = PySATOracle()
    finder = ReiterRemainderFinder(oracle)

    clauses = [
        [10],
        [-10],
        [-1, 20],
    ]

    remainders = finder.find_all(
        clauses=clauses,
        selectors=(1,),
    )

    assert remainders == ()

