import argparse
import csv
from dataclasses import asdict
from pathlib import Path

from timetable_revision.experiments.runner import (
    ExperimentResult,
    run_experiment_with_timeout,
)


ALGORITHMS = (
    "kernel",
    "partial-meet",
)


def build_result_row(
    instance_id: str,
    result: ExperimentResult,
    timeout_seconds: float,
) -> dict:
    row = {
        "instance_id": instance_id,
        **asdict(result),
        "timeout_seconds": timeout_seconds,
    }

    return row


def write_results_csv(
    rows: list[dict],
    output_path: str | Path,
) -> None:
    output_path = Path(output_path)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    fieldnames = [
    "instance_id",
    "algorithm",
    "status",
    "runtime_seconds",
    "sections",
    "beliefs",
    "candidate_atoms",
    "perturbations",
    "hard_clauses",
    "belief_clauses",
    "perturbation_clauses",
    "total_clauses",
    "sat_variables",
    "section_changes",
    "belief_changes",
    "timeout_seconds",
    ]

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
            delimiter=";",
        )

        writer.writeheader()
        writer.writerows(rows)


def run_experiment_suite(
    data_dir: str | Path,
    timeout_seconds: float,
    output_path: str | Path,
) -> list[dict]:
    data_dir = Path(data_dir)

    instance_id = data_dir.name

    rows = []

    for algorithm in ALGORITHMS:
        print(
            f"Executando {algorithm} "
            f"em {instance_id}..."
        )

        result = run_experiment_with_timeout(
            data_dir=data_dir,
            algorithm=algorithm,
            timeout_seconds=timeout_seconds,
        )

        row = build_result_row(
            instance_id=instance_id,
            result=result,
            timeout_seconds=timeout_seconds,
        )

        rows.append(row)

        print(
            f"  status: {result.status}"
        )

        print(
            "  runtime: "
            f"{result.runtime_seconds:.3f}s"
        )

        if result.status == "solved":
            print(
                "  section_changes: "
                f"{result.section_changes}"
            )

            print(
                "  belief_changes: "
                f"{result.belief_changes}"
            )

    write_results_csv(
        rows,
        output_path,
    )

    print(
        f"\nResultados salvos em: "
        f"{output_path}"
    )

    return rows


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Executa uma suíte experimental "
            "de revisão de alocação."
        )
    )

    parser.add_argument(
        "data_dir",
        type=Path,
        help="Diretório da instância.",
    )

    parser.add_argument(
        "--timeout",
        type=float,
        default=60.0,
        help=(
            "Timeout por algoritmo "
            "em segundos."
        ),
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "results/experiment_results.csv"
        ),
        help="Arquivo CSV de saída.",
    )

    args = parser.parse_args()

    run_experiment_suite(
        data_dir=args.data_dir,
        timeout_seconds=args.timeout,
        output_path=args.output,
    )


if __name__ == "__main__":
    main()