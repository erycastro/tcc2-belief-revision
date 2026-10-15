import csv
import shutil
from pathlib import Path

import pytest

from timetable_revision.experiments.batch import (
    run_batch_experiments,
)


def test_runs_multiple_instances(
    tmp_path,
):
    source = Path("data/sigaa")

    case_a = tmp_path / "case_a"
    case_b = tmp_path / "case_b"

    shutil.copytree(
        source,
        case_a,
    )

    shutil.copytree(
        source,
        case_b,
    )

    output_path = (
        tmp_path
        / "batch_results.csv"
    )

    rows = run_batch_experiments(
        data_dirs=[
            case_a,
            case_b,
        ],
        timeout_seconds=30,
        output_path=output_path,
    )

    assert len(rows) == 4

    assert {
        row["instance_id"]
        for row in rows
    } == {
        "case_a",
        "case_b",
    }

    assert {
        row["algorithm"]
        for row in rows
    } == {
        "kernel",
        "partial-meet",
    }

    assert output_path.exists()

    with output_path.open(
        encoding="utf-8",
    ) as file:
        reader = csv.DictReader(
            file,
            delimiter=";",
        )

        saved_rows = list(reader)

    assert len(saved_rows) == 4


def test_rejects_empty_instance_list(
    tmp_path,
):
    with pytest.raises(
        ValueError,
        match="pelo menos uma instância",
    ):
        run_batch_experiments(
            data_dirs=[],
            timeout_seconds=30,
            output_path=(
                tmp_path
                / "results.csv"
            ),
        )