
"""Testa preparacao de grades-base com salas reais reduzidas."""

from pathlib import Path

import pandas as pd
import pytest

from timetable_revision.experiments.prepare_reduced_rooms import (
    build_baseline,
    candidate_room_sets,
    prepare_candidates,
    validate_original,
)


def _toy_allocations() -> pd.DataFrame:
    return pd.DataFrame([
        {
            "disciplina": "A",
            "turma": "01",
            "meeting_index": 0,
            "horario": "SEG 10:00-12:00",
            "docente_atual": "P1",
            "sala": "S1",
        },
        {
            "disciplina": "A",
            "turma": "01",
            "meeting_index": 1,
            "horario": "TER 10:00-12:00",
            "docente_atual": "P1",
            "sala": "S1",
        },
        {
            "disciplina": "B",
            "turma": "01",
            "meeting_index": 0,
            "horario": "SEG 10:00-12:00",
            "docente_atual": "P2",
            "sala": "S2",
        },
        {
            "disciplina": "C",
            "turma": "01",
            "meeting_index": 0,
            "horario": "TER 10:00-12:00",
            "docente_atual": "P3",
            "sala": "S3",
        },
    ])


def test_selects_all_frequency_tie_alternatives():
    allocations = _toy_allocations()

    rooms = pd.DataFrame({
        "sala": ["S1", "S2", "S3"]
    })

    assert validate_original(allocations, rooms) == 2

    assert candidate_room_sets(allocations, 2) == (
        ("S1", "S2"),
        ("S1", "S3"),
    )


def test_redistribution_only_changes_excluded_rooms():
    original = _toy_allocations()

    result = build_baseline(
        original,
        ("S1", "S2"),
    )

    assert len(result) == 4

    assert list(result["sala"]) == [
        "S1", "S1", "S2", "S2"
    ]

    assert (
        result["horario"] == original["horario"]
    ).all()

    assert (
        result["docente_atual"] == original["docente_atual"]
    ).all()

    assert not result.duplicated(
        ["horario", "sala"]
    ).any()


def test_full_sigaa_batch_generates_two_valid_candidates(
    tmp_path: Path,
):
    source = Path(
        "results/final_battery_108_s50"
    )

    output = (
        tmp_path / "room_reduction"
    )

    summary = prepare_candidates(
        source,
        output,
    )

    assert len(summary) == 2
    assert summary["rooms"].tolist() == [13, 13]
    assert summary["meetings"].tolist() == [210, 210]

    assert summary["preserved_rooms"].tolist() == [
        174, 174
    ]

    assert summary["reassigned_meetings"].tolist() == [
        36, 36
    ]

    assert summary["affected_sections"].tolist() == [
        19, 19
    ]

    original = pd.read_csv(
        source / "input_allocations.csv",
        sep=";",
        encoding="utf-8-sig",
    )

    for candidate in summary["candidate"]:
        directory = output / candidate

        revised = pd.read_csv(
            directory / "input_allocations.csv",
            sep=";",
            encoding="utf-8-sig",
        )

        rooms = pd.read_csv(
            directory / "input_rooms.csv",
            sep=";",
            encoding="utf-8-sig",
        )

        changes = pd.read_csv(
            directory / "room_reassignments.csv",
            sep=";",
            encoding="utf-8-sig",
        )

        assert len(rooms) == 13
        assert len(changes) == 36

        assert not revised.duplicated(
            ["horario", "sala"]
        ).any()

        assert not revised.duplicated(
            ["horario", "docente_atual"]
        ).any()

        assert set(revised["sala"]) <= set(
            rooms["sala"]
        )

        for col in (
            "disciplina",
            "turma",
            "meeting_index",
            "horario",
            "docente_atual",
        ):
            assert revised[col].equals(
                original[col]
            )

    with pytest.raises(FileExistsError):
        prepare_candidates(
            source,
            output,
        )
