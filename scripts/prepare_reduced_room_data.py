"""Prepara grades reduzidas e seus cenarios experimentais."""

import argparse
from pathlib import Path

from timetable_revision.experiments.prepare_reduced_rooms import (
    prepare_candidates,
)
from timetable_revision.experiments.generate_reduced_room_scenarios import (
    prepare_reduced_room_scenarios,
)


def main():

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--input-dir",
        type=Path,
        default=Path(
            "results/final_battery_108_s50"
        ),
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--scenario-count",
        type=int,
        default=50,
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=2026,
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

    args = parser.parse_args()

    if args.output_dir.exists():
        parser.error("A pasta de saida ja existe.")

    if args.scenario_count <= 0:
        parser.error("scenario-count deve ser positivo.")

    for probability in (
        args.invalid_time_probability,
        args.invalid_room_probability,
    ):

        if not 0 <= probability <= 1:
            parser.error("Probabilidade fora de [0, 1].")

    candidates_dir = (
        args.output_dir / "candidates"
    )

    scenarios_dir = (
        args.output_dir / "scenarios"
    )

    candidate_summary = prepare_candidates(
        input_dir=args.input_dir,
        output_dir=candidates_dir,
    )

    generation_summary = prepare_reduced_room_scenarios(
        input_root=candidates_dir,
        output_root=scenarios_dir,
        scenario_count=args.scenario_count,
        seed=args.seed,
        invalid_time_probability=(
            args.invalid_time_probability
        ),
        invalid_room_probability=(
            args.invalid_room_probability
        ),
    )

    print("=== GRADES CANDIDATAS ===")

    print(
        candidate_summary.to_string(index=False)
    )

    print("=== CENARIOS EXPERIMENTAIS ===")

    print(
        generation_summary.to_string(index=False)
    )

    print("Saida:", args.output_dir)
    print("Nenhum operador foi executado.")


if __name__ == "__main__":
    main()
