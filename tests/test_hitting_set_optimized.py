import pytest

from timetable_revision.revision.hitting_set import (
    minimum_hitting_set,
)


def test_no_conflicts_requires_no_incision():
    result = minimum_hitting_set(
        universe=(1, 2, 3),
        conflict_sets=(),
    )

    assert result == ()


def test_empty_conflict_has_no_hitting_set():
    with pytest.raises(
        ValueError
    ):
        minimum_hitting_set(
            universe=(1, 2, 3),
            conflict_sets=(
                (),
            ),
        )


def test_conflict_outside_universe_has_no_hitting_set():
    with pytest.raises(
        ValueError
    ):
        minimum_hitting_set(
            universe=(1, 2, 3),
            conflict_sets=(
                (4,),
            ),
        )


def test_overlapping_conflicts_choose_shared_element():
    result = minimum_hitting_set(
        universe=(1, 2, 3),
        conflict_sets=(
            (1, 2),
            (2, 3),
        ),
    )

    assert result == (
        2,
    )


def test_independent_conflicts_preserve_universe_tie_break():
    result = minimum_hitting_set(
        universe=(
            1,
            2,
            3,
            4,
        ),
        conflict_sets=(
            (1, 2),
            (3, 4),
        ),
    )

    assert result == (
        1,
        3,
    )


def test_singleton_conflict_forces_element():
    result = minimum_hitting_set(
        universe=(
            1,
            2,
            3,
            4,
        ),
        conflict_sets=(
            (1,),
            (1, 2),
            (3, 4),
        ),
    )

    assert result == (
        1,
        3,
    )


def test_redundant_superset_does_not_change_solution():
    result = minimum_hitting_set(
        universe=(
            1,
            2,
            3,
        ),
        conflict_sets=(
            (1, 2),
            (1, 2, 3),
        ),
    )

    assert result == (
        1,
    )


def test_thirty_independent_singleton_conflicts():
    universe = tuple(
        range(
            1,
            31,
        )
    )

    conflict_sets = tuple(
        (element,)
        for element in universe
    )

    result = minimum_hitting_set(
        universe=universe,
        conflict_sets=(
            conflict_sets
        ),
    )

    assert result == universe


def test_duplicate_conflicts_do_not_change_solution():
    result = minimum_hitting_set(
        universe=(
            1,
            2,
            3,
        ),
        conflict_sets=(
            (1, 2),
            (1, 2),
            (2, 3),
        ),
    )

    assert result == (
        2,
    )


def test_unknown_elements_are_ignored_when_conflict_is_still_hittable():
    result = minimum_hitting_set(
        universe=(
            1,
            2,
        ),
        conflict_sets=(
            (1, 99),
            (2, 100),
        ),
    )

    assert result == (
        1,
        2,
    )