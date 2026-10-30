
"""Compara Kernel, Partial Meet e MaxSAT em cenarios SIGAA salvos.

Reutiliza os dados e as perturbacoes de uma bateria anterior,
sem modificar as entradas ou gerar novos cenarios.
"""

import argparse
from pathlib import Path

import pandas as pd

from timetable_revision.domain.allocation_perturbations import (
    InvalidRoom,
    InvalidTime,
)
from timetable_revision.domain.sigaa import Meeting
from timetable_revision.experiments.allocation_runner import (
    run_allocation_experiment_suite,
)
from timetable_revision.experiments.allocation_scenarios import (
    AllocationDisruptionScenario,
)


ALGORITHMS = (
    "kernel-reiter",
    "partial-meet-reiter",
    "maxsat-rc2",
)


def read_saved_scenarios(
    path: Path,
) -> tuple[AllocationDisruptionScenario, ...]:
    source = pd.read_csv(
        path,
        sep=";",
        encoding="utf-8-sig",
        dtype=str,
        keep_default_na=False,
    )

    required = {
        "scenario_id",
        "seed",
        "disruption_type",
        "disciplina",
        "turma",
        "dia",
        "inicio",
        "fim",
        "sala",
    }

    missing = required - set(source.columns)

    if missing:
        raise ValueError(
            f"Colunas ausentes em scenarios.csv: {sorted(missing)}"
        )

    scenarios = []

    for scenario_id, rows in source.groupby(
        "scenario_id",
        sort=False,
    ):
        seed_values = rows["seed"].unique()
        type_values = rows["disruption_type"].unique()

        if len(seed_values) != 1 or len(type_values) != 1:
            raise ValueError(
                f"Metadados inconsistentes: {scenario_id}"
            )

        disruption_type = type_values[0]
        perturbations = []

        for row in rows.itertuples(index=False):
            if not row.disciplina:
                # Cenario registrado sem perturbacoes.
                continue

            if disruption_type == "invalid_time":
                if not (row.dia and row.inicio and row.fim):
                    raise ValueError(
                        f"Horario incompleto: {scenario_id}"
                    )

                perturbations.append(
                    InvalidTime(
                        course_code=row.disciplina,
                        section_code=row.turma,
                        meeting=Meeting(
                            day=row.dia,
                            start_time=row.inicio,
                            end_time=row.fim,
                        ),
                    )
                )

            elif disruption_type == "invalid_room":
                if not row.sala:
                    raise ValueError(
                        f"Sala ausente: {scenario_id}"
                    )

                perturbations.append(
                    InvalidRoom(
                        course_code=row.disciplina,
                        section_code=row.turma,
                        room=row.sala,
                    )
                )

            else:
                raise ValueError(
                    "Tipo nao suportado no piloto: "
                    f"{disruption_type}"
                )

        scenarios.append(
            AllocationDisruptionScenario(
                scenario_id=scenario_id,
                seed=int(seed_values[0]),
                disruption_type=disruption_type,
                perturbations=tuple(perturbations),
            )
        )

    return tuple(scenarios)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Executa os tres metodos nos mesmos cenarios salvos."
        )
    )

    parser.add_argument(
        "--input-dir",
        type=Path,
        default=Path("results/pilot_15_sections"),
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("results/pilot_15_sections_maxsat_rc2"),
    )

    parser.add_argument(
        "--max-shift-minutes",
        type=int,
        default=None,
        help=(
            "Deslocamento temporal maximo, no mesmo dia. "
            "Sem a opcao, mantem os 25 horarios candidatos."
        ),
    )

    args = parser.parse_args()

    if args.max_shift_minutes is not None and args.max_shift_minutes < 0:
        parser.error("--max-shift-minutes deve ser nao negativo.")

    names = (
        "input_sigaa.csv",
        "input_preferences.csv",
        "input_rooms.csv",
        "input_allocations.csv",
        "scenarios.csv",
    )

    missing_files = [
        name
        for name in names
        if not (args.input_dir / name).is_file()
    ]

    if missing_files:
        raise FileNotFoundError(
            f"Arquivos ausentes em {args.input_dir}: "
            f"{missing_files}"
        )

    if args.input_dir.resolve() == args.output_dir.resolve():
        raise ValueError(
            "A pasta de saida deve ser diferente "
            "da pasta de entrada."
        )

    def load(name: str) -> pd.DataFrame:
        return pd.read_csv(
            args.input_dir / name,
            sep=";",
            encoding="utf-8-sig",
        )

    sigaa = load("input_sigaa.csv")
    preferences = load("input_preferences.csv")
    rooms = load("input_rooms.csv")
    allocations = load("input_allocations.csv")

    scenarios = read_saved_scenarios(
        args.input_dir / "scenarios.csv"
    )

    if not scenarios:
        raise ValueError(
            "Nenhum cenario encontrado no CSV."
        )

    print(
        f"Turmas: {len(sigaa)} | "
        f"Encontros: {len(allocations)}"
    )

    print(
        f"Cenarios: {len(scenarios)} | "
        f"Metodos: {', '.join(ALGORITHMS)}"
    )

    if args.max_shift_minutes is None:
        print("Janela temporal: livre")
    else:
        print(
            "Janela temporal: mesmo dia, "
            f"+/-{args.max_shift_minutes} minutos"
        )

    print(f"Saida: {args.output_dir}")

    results = run_allocation_experiment_suite(
        sigaa=sigaa,
        preferences=preferences,
        rooms=rooms,
        original_allocations=allocations,
        scenarios=scenarios,
        output_dir=args.output_dir,
        algorithms=ALGORITHMS,
        max_shift_minutes=args.max_shift_minutes,
    )

    print("\nComparacao:")

    for result in results:
        print(
            f"{result.scenario_id:22s} "
            f"{result.algorithm:22s} "
            f"status={result.status:6s} "
            f"HD={str(result.total_changes):>4s} "
            f"custo_RC2={str(result.maxsat_optimal_cost):>4s} "
            f"tempo={result.runtime_seconds:.3f}s"
        )

        if result.status != "solved":
            print(f"  Erro: {result.error_message}")

    problems = []

    for scenario in scenarios:
        current = [
            result
            for result in results
            if result.scenario_id == scenario.scenario_id
        ]

        if (
            len(current) != len(ALGORITHMS)
            or any(result.status != "solved" for result in current)
        ):
            problems.append(
                f"{scenario.scenario_id}: "
                "execucao incompleta ou com erro"
            )
            continue

        distances = {
            result.total_changes
            for result in current
        }

        if len(distances) != 1:
            problems.append(
                f"{scenario.scenario_id}: "
                f"HD divergente {distances}"
            )

        maxsat = next(
            result
            for result in current
            if result.algorithm == "maxsat-rc2"
        )

        if (
            maxsat.maxsat_optimal_cost
            != maxsat.total_changes
        ):
            problems.append(
                f"{scenario.scenario_id}: "
                "custo RC2 diferente da HD"
            )

    print(
        "\nResumo salvo em: "
        f"{args.output_dir / 'summary.csv'}"
    )

    if problems:
        raise SystemExit(
            "Verificacoes para investigar:\n"
            + "\n".join(problems)
        )

    print(
        "Verificacoes iniciais: OK "
        "(HD e custo concordam nos cenarios executados)."
    )


if __name__ == "__main__":
    main()
