
"""Testes do filtro de proximidade temporal."""

import pandas as pd
import pytest

from timetable_revision.io.sigaa_dataframe import (
    build_time_decision_candidates,
)
from timetable_revision.io.time_window import (
    filter_time_candidates_by_window,
)


def _allocations():
    return pd.DataFrame([
        {
            "disciplina": "QXD0176",
            "turma": "01A",
            "horario": "QUI 10:00-12:00",
            "docente_atual": "RENAN",
            "matriculados": 33,
            "capacidade": 40,
        },
        {
            "disciplina": "QXD0176",
            "turma": "01A",
            "horario": "SEX 10:00-12:00",
            "docente_atual": "RENAN",
            "matriculados": 33,
            "capacidade": 40,
        },
    ])


def test_default_preserves_all_time_candidates():
    allocations = _allocations()

    candidates = build_time_decision_candidates(
        allocations
    )

    filtered = filter_time_candidates_by_window(
        allocations,
        candidates,
    )

    assert len(filtered) == 50

    pd.testing.assert_frame_equal(
        filtered,
        candidates,
    )


def test_120_minute_window_restricts_each_meeting():
    allocations = _allocations()

    candidates = build_time_decision_candidates(
        allocations
    )

    filtered = filter_time_candidates_by_window(
        allocations,
        candidates,
        max_shift_minutes=120,
    )

    assert len(filtered) == 4

    first = set(
        filtered.loc[
            filtered["meeting_index"] == 0,
            "horario_candidato",
        ]
    )

    second = set(
        filtered.loc[
            filtered["meeting_index"] == 1,
            "horario_candidato",
        ]
    )

    assert first == {
        "QUI 08:00-10:00",
        "QUI 10:00-12:00",
    }

    assert second == {
        "SEX 08:00-10:00",
        "SEX 10:00-12:00",
    }


def test_zero_window_only_allows_original_time():
    allocations = _allocations()

    candidates = build_time_decision_candidates(
        allocations
    )

    filtered = filter_time_candidates_by_window(
        allocations,
        candidates,
        max_shift_minutes=0,
    )

    assert len(filtered) == 2

    assert set(
        filtered["horario_candidato"]
    ) == {
        "QUI 10:00-12:00",
        "SEX 10:00-12:00",
    }


def test_afternoon_window_uses_actual_minutes():
    allocations = pd.DataFrame([
        {
            "disciplina": "QXD0007",
            "turma": "02A",
            "horario": "SEG 15:30-17:30",
            "docente_atual": "PROF A",
            "matriculados": 33,
            "capacidade": 40,
        }
    ])

    candidates = build_time_decision_candidates(
        allocations
    )

    filtered = filter_time_candidates_by_window(
        allocations,
        candidates,
        max_shift_minutes=120,
    )

    assert set(
        filtered["horario_candidato"]
    ) == {
        "SEG 13:30-15:30",
        "SEG 15:30-17:30",
    }

    assert (
        "SEG 18:00-20:00"
        not in set(
            filtered["horario_candidato"]
        )
    )


def test_negative_window_is_rejected():
    allocations = _allocations()

    candidates = build_time_decision_candidates(
        allocations
    )

    with pytest.raises(
        ValueError,
        match="max_shift_minutes",
    ):
        filter_time_candidates_by_window(
            allocations,
            candidates,
            max_shift_minutes=-1,
        )


def test_missing_original_candidate_is_rejected():
    allocations = _allocations()

    candidates = build_time_decision_candidates(
        allocations
    )

    candidates = candidates.loc[
        ~(
            (candidates["meeting_index"] == 0)
            & (
                candidates["horario_candidato"]
                == "QUI 10:00-12:00"
            )
        )
    ].copy()

    with pytest.raises(
        ValueError,
        match="Horario original ausente",
    ):
        filter_time_candidates_by_window(
            allocations,
            candidates,
            max_shift_minutes=120,
        )
