from argparse import ArgumentParser
from pathlib import Path

from timetable_revision.application.revision_pipeline import (
    run_kernel_revision,
)
from timetable_revision.io.csv_loader import load_scenario
from timetable_revision.presentation.change_formatter import (
    format_changes,
)


def main(argv=None):
    parser = ArgumentParser(
        description="Executa a revisão de uma grade universitária."
    )

    parser.add_argument(
        "data_dir",
        type=Path,
        help="Pasta contendo os arquivos CSV do cenário.",
    )

    args = parser.parse_args(argv)

    scenario = load_scenario(args.data_dir)

    changes = run_kernel_revision(scenario)

    report = format_changes(
        changes,
        scenario.instance,
    )

    print(report)


if __name__ == "__main__":
    main()