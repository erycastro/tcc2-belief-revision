
"""Gera cenarios Lemos-like para duas grades-base com salas reduzidas.

Reutiliza o gerador existente e preserva as grades-base originais.
"""

import argparse
from pathlib import Path
from shutil import copy2

import pandas as pd

from timetable_revision.domain.allocation_perturbations import (
    InvalidRoom,
)
from timetable_revision.experiments.allocation_scenarios import (
    generate_lemos_like_scenarios,
    write_lemos_like_scenarios_csv,
)


INPUT_FILES = (
    "input_sigaa.csv",
    "input_preferences.csv",
    "input_rooms.csv",
    "input_allocations.csv",
)

CANDIDATES = (
    "candidate_01",
    "candidate_02",
)


def prepare_reduced_room_scenarios(
    input_root: str | Path,
    output_root: str | Path,
    scenario_count: int = 50,
    seed: int = 2026,
    invalid_time_probability: float = 0.21,
    invalid_room_probability: float = 0.25,
    expected_rooms: int = 13,
) -> pd.DataFrame:
    """Gera cenarios para cada candidata.

    InvalidTime deve coincidir entre as candidatas.
    InvalidRoom usa as alocacoes de cada grade-base.
    """

    input_root = Path(input_root)
    output_root = Path(output_root)

    if output_root.exists():
        raise FileExistsError(
            "A pasta de saida ja existe: "
            f"{output_root}"
        )

    if scenario_count <= 0:
        raise ValueError(
            "scenario_count deve ser positivo."
        )

    prepared = []
    reference_times = None

    # Valida as entradas antes de criar a saida.
    for name in CANDIDATES:
        source = input_root / name

        missing = [
            filename
            for filename in INPUT_FILES
            if not (source / filename).is_file()
        ]

        if missing:
            raise FileNotFoundError(
                f"Arquivos ausentes em {source}: "
                f"{missing}"
            )

        allocations = pd.read_csv(
            source / "input_allocations.csv",
            sep=";",
            encoding="utf-8-sig",
            dtype={
                "disciplina": str,
                "turma": str,
                "sala": str,
            },
        )

        rooms = pd.read_csv(
            source / "input_rooms.csv",
            sep=";",
            encoding="utf-8-sig",
            dtype={"sala": str},
        )

        required = {
            "disciplina",
            "turma",
            "horario",
            "sala",
        }

        if not required <= set(allocations.columns):
            raise ValueError(
                "Colunas ausentes nas alocacoes "
                f"de {name}."
            )

        if "sala" not in rooms.columns:
            raise ValueError(
                f"Coluna sala ausente em {name}."
            )

        if (
            allocations.empty
            or allocations[list(required)].isna().any().any()
        ):
            raise ValueError(
                f"Alocacoes vazias ou incompletas: {name}"
            )

        room_domain = set(rooms["sala"])

        if len(room_domain) != expected_rooms:
            raise ValueError(
                f"{name}: esperadas {expected_rooms} salas, "
                f"encontradas {len(room_domain)}."
            )

        if not set(allocations["sala"]) <= room_domain:
            raise ValueError(
                f"{name}: alocacao usa sala fora do dominio."
            )

        scenarios = generate_lemos_like_scenarios(
            allocations=allocations,
            scenario_count=scenario_count,
            seed=seed,
            invalid_time_probability=(
                invalid_time_probability
            ),
            invalid_room_probability=(
                invalid_room_probability
            ),
        )

        time_scenarios = tuple(
            (
                scenario.scenario_id,
                scenario.seed,
                scenario.perturbations,
            )
            for scenario in scenarios
            if scenario.disruption_type == "invalid_time"
        )

        if reference_times is None:
            reference_times = time_scenarios
        elif time_scenarios != reference_times:
            raise ValueError(
                "InvalidTime difere entre as candidatas. "
                "Verifique os horarios e turmas."
            )

        for scenario in scenarios:
            if scenario.disruption_type != "invalid_room":
                continue

            for perturbation in scenario.perturbations:
                if not isinstance(perturbation, InvalidRoom):
                    raise AssertionError(
                        "Perturbacao InvalidRoom inesperada."
                    )

                if perturbation.room not in room_domain:
                    raise AssertionError(
                        "Cenario utiliza sala excluida."
                    )

        prepared.append(
            (name, source, allocations, scenarios)
        )

    output_root.mkdir(parents=True)

    summary_rows = []

    for name, source, allocations, scenarios in prepared:
        destination = output_root / name
        destination.mkdir()

        # Copia as entradas, sem alterar as grades-base.
        for filename in INPUT_FILES:
            copy2(
                source / filename,
                destination / filename,
            )

        write_lemos_like_scenarios_csv(
            scenarios,
            destination / "scenarios.csv",
        )

        time_scenarios = [
            scenario
            for scenario in scenarios
            if scenario.disruption_type == "invalid_time"
        ]

        room_scenarios = [
            scenario
            for scenario in scenarios
            if scenario.disruption_type == "invalid_room"
        ]

        summary_rows.append({
            "candidate": name,
            "rooms": len(set(
                allocations["sala"]
            )),
            "meetings": len(allocations),
            "time_scenarios": len(time_scenarios),
            "room_scenarios": len(room_scenarios),
            "time_perturbations": sum(
                len(scenario.perturbations)
                for scenario in time_scenarios
            ),
            "room_perturbations": sum(
                len(scenario.perturbations)
                for scenario in room_scenarios
            ),
            "room_candidates": len(
                allocations[
                    ["disciplina", "turma", "sala"]
                ].drop_duplicates()
            ),
            "seed": seed,
            "invalid_time_probability": (
                invalid_time_probability
            ),
            "invalid_room_probability": (
                invalid_room_probability
            ),
        })

    summary = pd.DataFrame(summary_rows)

    summary.to_csv(
        output_root / "generation_summary.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    return summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--input-dir",
        type=Path,
        default=Path(
            "results/room_reduction_13_candidates"
        ),
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(
            "results/room_reduction_13_scenarios"
        ),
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

    summary = prepare_reduced_room_scenarios(
        input_root=args.input_dir,
        output_root=args.output_dir,
        scenario_count=args.scenario_count,
        seed=args.seed,
        invalid_time_probability=(
            args.invalid_time_probability
        ),
        invalid_room_probability=(
            args.invalid_room_probability
        ),
    )

    print(
        summary.to_string(index=False)
    )

    print(
        f"Cenarios salvos em: {args.output_dir}"
    )

    print(
        "Nenhum resolvedor foi executado nesta etapa."
    )


if __name__ == "__main__":
    main()
