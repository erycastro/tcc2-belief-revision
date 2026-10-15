from timetable_revision.revision.partial_meet_black_box import (
    BlackBoxRemainderFinder,
)
from timetable_revision.sat.pysat_oracle import (
    PySATOracle,
)


def test_returns_full_base_when_already_consistent():
    oracle = PySATOracle()
    finder = BlackBoxRemainderFinder(oracle)

    clauses = [
        [-1, 10],
        [-2, 20],
    ]

    remainder = finder.find_one(
        clauses=clauses,
        selectors=(1, 2),
    )

    assert remainder == (1, 2)


def test_finds_remainder_when_one_belief_must_be_removed():
    oracle = PySATOracle()
    finder = BlackBoxRemainderFinder(oracle)

    # selector 1 -> x10
    # selector 2 -> x20
    #
    # x10 e x20 não podem ser verdadeiros juntos.
    clauses = [
        [-1, 10],
        [-2, 20],
        [-10, -20],
    ]

    remainder = finder.find_one(
        clauses=clauses,
        selectors=(1, 2),
    )

    assert len(remainder) == 1
    assert remainder in (
        (1,),
        (2,),
    )


def test_remainder_is_maximal_consistent():
    oracle = PySATOracle()
    finder = BlackBoxRemainderFinder(oracle)

    clauses = [
        [-1, 10],
        [-2, 20],
        [-3, 30],

        # 10 e 20 entram em conflito.
        [-10, -20],
    ]

    remainder = finder.find_one(
        clauses=clauses,
        selectors=(1, 2, 3),
    )

    assert 3 in remainder
    assert len(remainder) == 2

    result = oracle.solve(
        clauses=clauses,
        assumptions=remainder,
    )

    assert result.satisfiable

    missing = (
        set((1, 2, 3))
        - set(remainder)
    )

    assert len(missing) == 1

    missing_selector = next(
        iter(missing)
    )

    extended_result = oracle.solve(
        clauses=clauses,
        assumptions=(
            *remainder,
            missing_selector,
        ),
    )

    assert not extended_result.satisfiable


def test_returns_none_when_background_is_inconsistent():
    oracle = PySATOracle()
    finder = BlackBoxRemainderFinder(oracle)

    clauses = [
        [10],
        [-10],
        [-1, 20],
    ]

    remainder = finder.find_one(
        clauses=clauses,
        selectors=(1,),
    )

    assert remainder is None

def test_respects_required_selectors():
    oracle = PySATOracle()
    finder = BlackBoxRemainderFinder(oracle)

    clauses = [
        [-1, 10],
        [-2, 20],
        [-3, 30],
        [-10, -20],
    ]

    remainder = finder.find_one(
        clauses=clauses,
        selectors=(1, 2, 3),
        required_selectors=(1,),
    )

    assert remainder is not None
    assert set(remainder) == {1, 3}