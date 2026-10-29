
"""Testes leves do gerador para as duas candidatas de salas."""

from pathlib import Path

import pandas as pd
import pytest

from timetable_revision.experiments.generate_reduced_room_scenarios import (
    prepare_reduced_room_scenarios,
)


def _make_candidates(root: Path) -> None:
    for name, second_room in (
        ("candidate_01", "S2"),
        ("candidate_02", "S3"),
    ):
        directory = root / name
        directory.mkdir(parents=True)

        allocations = pd.DataFrame([
            {
                "disciplina": "A",
                "turma": "01",
                "meeting_index": 0,
                "horario": "SEG 08:00-10:00",
                "sala": "S1",
            },
            {
                "disciplina": "A",
                "turma": "01",
                "meeting_index": 1,
                "horario": "TER 08:00-10:00",
                "sala": "S1",
            },
            {
                "disciplina": "B",
                "turma": "01",
                "meeting_index": 0,
                "horario": "SEG 08:00-10:00",
                "sala": second_room,
            },
        ])

        rooms = pd.DataFrame({
            "sala": ["S1", second_room],
        })

        for filename, data in (
            ("input_sigaa.csv", allocations),
            ("input_preferences.csv", allocations),
            ("input_rooms.csv", rooms),
            ("input_allocations.csv", allocations),
        ):
            data.to_csv(
                directory / filename,
                sep=";",
                index=False,
                encoding="utf-8-sig",
            )


def test_generates_scenarios_for_both_candidates(
    tmp_path,
):
    source = tmp_path / "source"
    destination = tmp_path / "output"

    _make_candidates(source)

    summary = prepare_reduced_room_scenarios(
        input_root=source,
        output_root=destination,
        scenario_count=2,
        seed=2026,
        invalid_time_probability=1.0,
        invalid_room_probability=1.0,
        expected_rooms=2,
    )

    assert len(summary) == 2
    assert summary["time_scenarios"].tolist() == [2, 2]
    assert summary["room_scenarios"].tolist() == [2, 2]
    assert summary["time_perturbations"].tolist() == [6, 6]
    assert summary["room_perturbations"].tolist() == [4, 4]

    time_rows = []

    for name in ("candidate_01", "candidate_02"):
        directory = destination / name

        for filename in (
            "input_sigaa.csv",
            "input_preferences.csv",
            "input_rooms.csv",
            "input_allocations.csv",
            "scenarios.csv",
        ):
            assert (directory / filename).is_file()

        scenarios = pd.read_csv(
            directory / "scenarios.csv",
            sep=";",
            encoding="utf-8-sig",
        )

        assert set(scenarios["disruption_type"]) == {
            "invalid_time",
            "invalid_room",
        }

        rooms = set(
            pd.read_csv(
                directory / "input_rooms.csv",
                sep=";",
            )["sala"]
        )

        room_rows = scenarios.loc[
            scenarios["disruption_type"] == "invalid_room"
        ]

        assert set(room_rows["sala"]) <= rooms

        time_rows.append(
            scenarios.loc[
                scenarios["disruption_type"] == "invalid_time"
            ].reset_index(drop=True)
        )

    pd.testing.assert_frame_equal(
        time_rows[0],
        time_rows[1],
    )


def test_generation_is_reproducible_and_safe(
    tmp_path,
):
    source = tmp_path / "source"
    _make_candidates(source)

    first = tmp_path / "first"
    second = tmp_path / "second"

    kwargs = {
        "scenario_count": 3,
        "seed": 2026,
        "expected_rooms": 2,
    }

    prepare_reduced_room_scenarios(
        source, first, **kwargs
    )

    prepare_reduced_room_scenarios(
        source, second, **kwargs
    )

    for name in ("candidate_01", "candidate_02"):
        assert (
            first / name / "scenarios.csv"
        ).read_bytes() == (
            second / name / "scenarios.csv"
        ).read_bytes()

    with pytest.raises(FileExistsError):
        prepare_reduced_room_scenarios(
            source, first, **kwargs
        )


def test_rejects_room_outside_reduced_domain(
    tmp_path,
):
    source = tmp_path / "source"
    _make_candidates(source)

    path = (
        source / "candidate_02"
        / "input_allocations.csv"
    )

    allocations = pd.read_csv(
        path,
        sep=";",
    )

    allocations.loc[0, "sala"] = "SALA EXCLUIDA"

    allocations.to_csv(
        path,
        sep=";",
        index=False,
    )

    destination = tmp_path / "output"

    with pytest.raises(
        ValueError,
        match="fora do dominio",
    ):
        prepare_reduced_room_scenarios(
            input_root=source,
            output_root=destination,
            scenario_count=1,
            expected_rooms=2,
        )

    assert not destination.exists()
