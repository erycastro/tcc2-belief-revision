import pytest

from timetable_revision.revision.hitting_set import (
    minimum_hitting_set,
)


def test_returns_empty_set_when_there_are_no_conflicts() -> None:
    result = minimum_hitting_set(
        universe=(1, 2, 3),
        conflict_sets=(),
    )

    assert result == ()


def test_finds_single_element_that_hits_multiple_conflicts() -> None:
    result = minimum_hitting_set(
        universe=(1, 2, 3),
        conflict_sets=(
            (1, 2),
            (2, 3),
        ),
    )

    assert result == (2,)


def test_finds_two_elements_when_one_is_not_enough() -> None:
    result = minimum_hitting_set(
        universe=(1, 2, 3, 4),
        conflict_sets=(
            (1, 2),
            (3, 4),
        ),
    )

    assert len(result) == 2
    assert set(result).intersection({1, 2})
    assert set(result).intersection({3, 4})


def test_rejects_empty_conflict_set() -> None:
    with pytest.raises(
        ValueError,
        match="conjunto conflitante vazio",
    ):
        minimum_hitting_set(
            universe=(1, 2, 3),
            conflict_sets=(
                (),
                (1, 2),
            ),
        )