from timetable_revision.revision.partial_meet_glass_box import (
    GlassBoxRemainderFinder,
)
from timetable_revision.revision.partial_meet_reiter import (
    ReiterRemainderFinder,
)
from timetable_revision.sat.pysat_oracle import (
    PySATOracle,
)


def _is_satisfiable(
    oracle,
    clauses,
    assumptions,
):
    return oracle.solve(
        clauses=clauses,
        assumptions=assumptions,
    ).satisfiable


def test_glass_box_returns_maximal_remainder():
    # Não podem coexistir:
    #
    # 1 com 2
    # 2 com 3
    #
    # Os remainders maximais são:
    #
    # {1, 3}
    # {2}
    clauses = [
        [-1, -2],
        [-2, -3],
    ]

    selectors = (
        1,
        2,
        3,
    )

    oracle = PySATOracle()

    try:
        finder = GlassBoxRemainderFinder(
            oracle
        )

        remainder = finder.find_one(
            clauses=clauses,
            selectors=selectors,
        )

        assert remainder is not None

        assert _is_satisfiable(
            oracle,
            clauses,
            remainder,
        )

        remainder_set = set(
            remainder
        )

        # Nenhum seletor ausente pode ser recolocado.
        for selector in selectors:
            if selector in remainder_set:
                continue

            candidate = tuple(
                current
                for current in selectors
                if (
                    current in remainder_set
                    or current == selector
                )
            )

            assert not _is_satisfiable(
                oracle,
                clauses,
                candidate,
            )

    finally:
        oracle.close()


def test_glass_box_respects_required_selectors():
    clauses = [
        [-1, -2],
        [-2, -3],
    ]

    oracle = PySATOracle()

    try:
        finder = GlassBoxRemainderFinder(
            oracle
        )

        remainder = finder.find_one(
            clauses=clauses,
            selectors=(1, 2, 3),
            required_selectors=(2,),
        )

        assert remainder is not None
        assert set(remainder) == {2}

    finally:
        oracle.close()


def test_glass_box_returns_none_for_impossible_required_set():
    clauses = [
        [-1, -2],
    ]

    oracle = PySATOracle()

    try:
        finder = GlassBoxRemainderFinder(
            oracle
        )

        remainder = finder.find_one(
            clauses=clauses,
            selectors=(1, 2),
            required_selectors=(1, 2),
        )

        assert remainder is None

    finally:
        oracle.close()


def test_reiter_glass_box_finds_all_remainders():
    # Remainders maximais:
    #
    # {1, 3}
    # {2}
    clauses = [
        [-1, -2],
        [-2, -3],
    ]

    oracle = PySATOracle()

    try:
        finder = ReiterRemainderFinder(
            oracle
        )

        remainders = finder.find_all(
            clauses=clauses,
            selectors=(1, 2, 3),
        )

        normalized = {
            frozenset(remainder)
            for remainder in remainders
        }

        assert normalized == {
            frozenset({1, 3}),
            frozenset({2}),
        }

    finally:
        oracle.close()