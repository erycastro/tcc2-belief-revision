import argparse
from pathlib import Path

from timetable_revision.experiments.runner import (
    run_experiment_with_timeout,
)
from timetable_revision.experiments.suite import (
    ALGORITHMS,
    build_result_row,
    write_results_csv,
)


def run_batch_experiments(
    data_dirs: list[str | Path],
    timeout_seconds: float,
    output_path: str | Path,
) -> list[dict]:
    if not data_dirs:
        raise ValueError(
            "É necessário informar pelo menos uma instância."
        )

    rows = []

    for data_dir in data_dirs:
        data_dir = Path(data_dir)
        instance_id = data_dir.name

        print(
            f"\nInstância: {instance_id}"
        )

        for algorithm in ALGORITHMS:
            print(
                f"  Executando {algorithm}..."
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
                f"    status: {result.status}"
            )

            print(
                "    runtime: "
                f"{result.runtime_seconds:.3f}s"
            )

            if result.status == "solved":
                print(
                    "    section_changes: "
                    f"{result.section_changes}"
                )

                print(
                    "    belief_changes: "
                    f"{result.belief_changes}"
                )

    write_results_csv(
        rows,
        output_path,
    )

    print(
        "\nResultados salvos em: "
        f"{output_path}"
    )

    return rows


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Executa Kernel e Partial Meet "
            "sobre múltiplas instâncias."
        )
    )

    parser.add_argument(
        "data_dirs",
        nargs="+",
        type=Path,
        help=(
            "Diretórios das instâncias "
            "experimentais."
        ),
    )

    parser.add_argument(
        "--timeout",
        type=float,
        default=60.0,
        help=(
            "Timeout por algoritmo, "
            "em segundos."
        ),
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "results/batch_results.csv"
        ),
        help="Arquivo CSV de saída.",
    )

    args = parser.parse_args()

    run_batch_experiments(
        data_dirs=args.data_dirs,
        timeout_seconds=args.timeout,
        output_path=args.output,
    )


if __name__ == "__main__":
    main()