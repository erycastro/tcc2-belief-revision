import argparse
from pathlib import Path

from timetable_revision.application.allocation_revision_pipeline import (
    run_allocation_kernel_revision,
    run_allocation_partial_meet_revision,
)
from timetable_revision.io.allocation_perturbation_loader import (
    load_allocation_perturbations,
)
from timetable_revision.io.professor_preferences_loader import (
    load_professor_preferences,
)
from timetable_revision.io.sigaa_dataframe import (
    load_sigaa_dataframe,
)
from timetable_revision.presentation.allocation_change_formatter import (
    format_allocation_changes,
)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=(
            "Revisão de alocação de docentes "
            "em turmas no formato SIGAA"
        )
    )

    parser.add_argument(
        "data_dir",
        type=Path,
        help=(
            "Pasta contendo turmas.csv, "
            "preferencias.csv e "
            "perturbacoes_alocacao.csv"
        ),
    )

    parser.add_argument(
        "method",
        choices=[
            "kernel",
            "partial-meet",
        ],
        help="Método de revisão",
    )

    args = parser.parse_args(argv)

    sigaa_path = (
        args.data_dir
        / "turmas.csv"
    )

    preferences_path = (
        args.data_dir
        / "preferencias.csv"
    )

    perturbations_path = (
        args.data_dir
        / "perturbacoes_alocacao.csv"
    )

    sigaa = load_sigaa_dataframe(
        sigaa_path
    )

    preferences = (
        load_professor_preferences(
            preferences_path
        )
    )

    perturbations = (
        load_allocation_perturbations(
            perturbations_path
        )
    )

    if args.method == "kernel":
        result = (
            run_allocation_kernel_revision(
                sigaa,
                preferences,
                perturbations,
            )
        )
    else:
        result = (
            run_allocation_partial_meet_revision(
                sigaa,
                preferences,
                perturbations,
            )
        )

    print(
        format_allocation_changes(
            result.changes
        )
    )

    print(
        "\n--- SIGAA REVISADO ---\n"
    )

    print(
        result.revised_sigaa.to_string(
            index=False
        )
    )


if __name__ == "__main__":
    main()