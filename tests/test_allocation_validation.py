import pandas as pd
import pytest

from timetable_revision.application.allocation_validation import (
    AllocationInputError,
    validate_allocation_inputs,
)


def make_sigaa():
    return pd.DataFrame(
        [
            {
                "disciplina": "QXD0010",
                "turma": "01A",
                "docente": "ATILIO",
                "horarios": (
                    "SEG 08:00-10:00|"
                    "TER 08:00-10:00"
                ),
                "matriculados": 40,
                "capacidade": 42,
            }
        ]
    )


def make_preferences():
    return pd.DataFrame(
        [
            {
                "docente": "ATILIO",
                "disciplina": "QXD0010",
                "prioridade": 1,
            },
            {
                "docente": "RENAN",
                "disciplina": "QXD0010",
                "prioridade": 2,
            },
        ]
    )


def test_accepts_valid_inputs():
    validate_allocation_inputs(
        make_sigaa(),
        make_preferences(),
    )


def test_rejects_duplicate_preferences():
    preferences = make_preferences()

    preferences = pd.concat(
        [
            preferences,
            preferences.iloc[[0]],
        ],
        ignore_index=True,
    )

    with pytest.raises(
        AllocationInputError,
        match="preferências duplicadas",
    ):
        validate_allocation_inputs(
            make_sigaa(),
            preferences,
        )


def test_rejects_current_professor_not_eligible():
    preferences = pd.DataFrame(
        [
            {
                "docente": "RENAN",
                "disciplina": "QXD0010",
                "prioridade": 1,
            }
        ]
    )

    with pytest.raises(
        AllocationInputError,
        match="não aparecem como candidatos",
    ):
        validate_allocation_inputs(
            make_sigaa(),
            preferences,
        )


def test_rejects_course_without_candidates():
    preferences = pd.DataFrame(
        [
            {
                "docente": "RENAN",
                "disciplina": "QXD0176",
                "prioridade": 1,
            }
        ]
    )

    with pytest.raises(
        AllocationInputError,
        match="sem nenhum docente candidato",
    ):
        validate_allocation_inputs(
            make_sigaa(),
            preferences,
        )
