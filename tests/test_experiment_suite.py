import csv

from timetable_revision.experiments.suite import (
    run_experiment_suite,
)


def test_runs_suite_and_writes_csv(
    tmp_path,
):
    output_path = (
        tmp_path
        / "results.csv"
    )

    rows = run_experiment_suite(
        data_dir="data/sigaa",
        timeout_seconds=30,
        output_path=output_path,
    )

    assert len(rows) == 2

    algorithms = {
        row["algorithm"]
        for row in rows
    }

    assert algorithms == {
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

    assert len(saved_rows) == 2

    assert {
        row["algorithm"]
        for row in saved_rows
    } == {
        "kernel",
        "partial-meet",
    }


def test_suite_records_instance_id(
    tmp_path,
):
    output_path = (
        tmp_path
        / "results.csv"
    )

    rows = run_experiment_suite(
        data_dir="data/sigaa",
        timeout_seconds=30,
        output_path=output_path,
    )

    assert all(
        row["instance_id"]
        == "sigaa"
        for row in rows
    )