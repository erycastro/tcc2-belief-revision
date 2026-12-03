"""Prepara os dados para os experimentos de revisao."""

import argparse
from pathlib import Path

from timetable_revision.experiments.preparation import (
    prepare_experimental_data,
)


def main():

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path("data/sigaa_lemos_2026_2"),
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--max-sections",
        type=int,
        default=0,
        help="Use 0 para todas as turmas elegiveis.",
    )

    parser.add_argument(
        "--scenario-count",
        type=int,
        default=50,
    )

    parser.add_argument(
        "--invalid-time-probability",
        type=float,
        default=0.21,
    )

    parser.add_argument(
        "--invalid-room-probability",
        type=float,
        default=0.25,
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=2026,
    )

    args = parser.parse_args()

    if args.output_dir.exists():
        parser.error("A pasta de saida ja existe.")

    if args.max_sections < 0:
        parser.error("max-sections deve ser >= 0.")

    if args.scenario_count <= 0:
        parser.error("scenario-count deve ser positivo.")

    for probability in (
        args.invalid_time_probability,
        args.invalid_room_probability,
    ):

        if not 0 <= probability <= 1:
            parser.error("Probabilidade fora de [0, 1].")

    prepare_experimental_data(
        data_dir=args.data_dir,
        output_dir=args.output_dir,
        max_sections=(
            None
            if args.max_sections == 0
            else args.max_sections
        ),
        scenario_count=args.scenario_count,
        invalid_time_probability=(
            args.invalid_time_probability
        ),
        invalid_room_probability=(
            args.invalid_room_probability
        ),
        seed=args.seed,
    )

    print("Entradas salvas em:", args.output_dir)
    print("Nenhum operador foi executado.")


if __name__ == "__main__":
    main()
