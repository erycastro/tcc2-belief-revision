from argparse import ArgumentParser
from pathlib import Path
from timetable_revision.io.csv_writer import write_changes_csv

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

    output_path = args.data_dir / "alteracoes.csv"

    write_changes_csv(
        changes,
        scenario.instance,
        output_path,
    )

    print()
    print(f"Arquivo de alterações salvo em: {output_path}")


if __name__ == "__main__":
    main()