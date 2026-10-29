
"""Prepara grades-base com o numero minimo de salas para horarios fixos.

Mantem os horarios e docentes originais. Nao aplica restricoes de
capacidade nem tipo de sala. Gera todas as alternativas empatadas
no limite de frequencia, sem escolher uma arbitrariamente.
"""

import argparse
from itertools import combinations
from pathlib import Path

import pandas as pd


INPUT_FILES = (
    "input_sigaa.csv",
    "input_preferences.csv",
    "input_rooms.csv",
    "input_allocations.csv",
)


def read_input_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, sep=";", encoding="utf-8-sig")


def write_csv(data: pd.DataFrame, path: Path) -> None:
    data.to_csv(path, sep=";", index=False, encoding="utf-8-sig")


def validate_original(
    allocations: pd.DataFrame,
    rooms: pd.DataFrame,
) -> int:
    required = {
        "disciplina", "turma", "meeting_index", "horario",
        "docente_atual", "sala",
    }

    missing = required - set(allocations.columns)

    if missing:
        raise ValueError(
            f"Colunas ausentes em alocacoes: {sorted(missing)}"
        )

    if "sala" not in rooms.columns:
        raise ValueError("Coluna 'sala' ausente no dominio.")

    if allocations.empty:
        raise ValueError("A grade original esta vazia.")

    if allocations[list(required)].isna().any().any():
        raise ValueError(
            "A grade possui dados obrigatorios ausentes."
        )

    domain = set(
        rooms["sala"].astype(str).str.strip()
    )
    original_rooms = set(
        allocations["sala"].astype(str).str.strip()
    )

    if not original_rooms <= domain:
        raise ValueError(
            "Salas originais fora do dominio: "
            f"{sorted(original_rooms - domain)}"
        )

    if rooms["sala"].astype(str).str.strip().duplicated().any():
        raise ValueError("O dominio possui salas duplicadas.")

    if allocations.duplicated(
        ["disciplina", "turma", "meeting_index"]
    ).any():
        raise ValueError(
            "Ha encontros duplicados na grade original."
        )

    if allocations.duplicated(
        ["horario", "sala"]
    ).any():
        raise ValueError(
            "A grade original possui conflito de sala."
        )

    if allocations.duplicated(
        ["horario", "docente_atual"]
    ).any():
        raise ValueError(
            "A grade original possui conflito de docente."
        )

    return int(
        allocations.groupby("horario").size().max()
    )


def candidate_room_sets(
    allocations: pd.DataFrame,
    room_count: int,
) -> tuple[tuple[str, ...], ...]:
    """Seleciona por frequencia e considera empates no corte."""

    counts = allocations["sala"].value_counts().to_dict()

    ranked = sorted(
        counts,
        key=lambda room: (-counts[room], room),
    )

    if len(ranked) < room_count:
        raise ValueError(
            "Ha menos salas usadas do que o minimo necessario."
        )

    cutoff = counts[ranked[room_count - 1]]

    fixed = sorted(
        room
        for room in ranked
        if counts[room] > cutoff
    )

    tied = sorted(
        room
        for room in ranked
        if counts[room] == cutoff
    )

    slots = room_count - len(fixed)

    return tuple(
        tuple(sorted(fixed + list(extra)))
        for extra in combinations(tied, slots)
    )


def build_baseline(
    allocations: pd.DataFrame,
    selected_rooms: tuple[str, ...],
) -> pd.DataFrame:
    """Realoca somente encontros de salas excluidas."""

    output = allocations.reset_index(drop=True).copy()
    selected = set(selected_rooms)

    if len(selected) != len(selected_rooms):
        raise ValueError(
            "Salas selecionadas duplicadas."
        )

    for _, indices in output.groupby(
        "horario", sort=True
    ).groups.items():

        indices = list(indices)

        retained = [
            idx
            for idx in indices
            if output.at[idx, "sala"] in selected
        ]

        occupied = {
            output.at[idx, "sala"]
            for idx in retained
        }

        if len(occupied) != len(retained):
            raise ValueError(
                "Conflito na grade original em um horario."
            )

        free = sorted(selected - occupied)

        excluded = sorted(
            (
                idx
                for idx in indices
                if idx not in retained
            ),
            key=lambda idx: (
                str(output.at[idx, "disciplina"]),
                str(output.at[idx, "turma"]),
                int(output.at[idx, "meeting_index"]),
            ),
        )

        if len(excluded) > len(free):
            raise ValueError(
                "Nao ha salas suficientes em um horario."
            )

        for idx, new_room in zip(excluded, free):
            output.at[idx, "sala"] = new_room

    unchanged_columns = [
        column
        for column in allocations
        if column != "sala"
    ]

    pd.testing.assert_frame_equal(
        output[unchanged_columns].reset_index(drop=True),
        allocations[unchanged_columns].reset_index(drop=True),
    )

    if not set(output["sala"]) <= selected:
        raise AssertionError(
            "Grade usa sala excluida."
        )

    if output.duplicated(
        ["horario", "sala"]
    ).any():
        raise AssertionError(
            "Grade gerada possui conflito de sala."
        )

    if output.duplicated(
        ["horario", "docente_atual"]
    ).any():
        raise AssertionError(
            "Grade gerada possui conflito de docente."
        )

    return output


def prepare_candidates(
    input_dir: Path,
    output_dir: Path,
) -> pd.DataFrame:

    if output_dir.exists():
        raise FileExistsError(
            "Pasta de saida ja existe; "
            f"nao sobrescrever: {output_dir}"
        )

    missing = [
        name
        for name in INPUT_FILES
        if not (input_dir / name).is_file()
    ]

    if missing:
        raise FileNotFoundError(
            f"Entradas ausentes: {missing}"
        )

    inputs = {
        name: read_input_csv(input_dir / name)
        for name in INPUT_FILES
    }

    allocations = inputs["input_allocations.csv"]
    rooms = inputs["input_rooms.csv"]

    room_count = validate_original(
        allocations,
        rooms,
    )

    alternatives = candidate_room_sets(
        allocations,
        room_count,
    )

    output_dir.mkdir(parents=True)

    summaries = []
    original = allocations.reset_index(drop=True)

    for number, selected in enumerate(
        alternatives,
        start=1,
    ):
        candidate_dir = (
            output_dir / f"candidate_{number:02d}"
        )
        candidate_dir.mkdir()

        revised = build_baseline(
            original,
            selected,
        )

        changed_mask = (
            original["sala"] != revised["sala"]
        )

        changed = revised.loc[
            changed_mask,
            [
                "disciplina",
                "turma",
                "meeting_index",
                "horario",
            ],
        ].copy()

        changed["sala_original"] = (
            original.loc[
                changed_mask, "sala"
            ].to_numpy()
        )

        changed["sala_nova"] = (
            revised.loc[
                changed_mask, "sala"
            ].to_numpy()
        )

        write_csv(
            inputs["input_sigaa.csv"],
            candidate_dir / "input_sigaa.csv",
        )

        write_csv(
            inputs["input_preferences.csv"],
            candidate_dir / "input_preferences.csv",
        )

        write_csv(
            rooms.loc[
                rooms["sala"].isin(selected)
            ].copy(),
            candidate_dir / "input_rooms.csv",
        )

        write_csv(
            revised,
            candidate_dir / "input_allocations.csv",
        )

        write_csv(
            changed,
            candidate_dir / "room_reassignments.csv",
        )

        summaries.append({
            "candidate": candidate_dir.name,
            "rooms": len(selected),
            "meetings": len(revised),
            "preserved_rooms": int(
                (~changed_mask).sum()
            ),
            "reassigned_meetings": int(
                changed_mask.sum()
            ),
            "affected_sections": len(
                changed[
                    ["disciplina", "turma"]
                ].drop_duplicates()
            ),
            "rooms_selected": " | ".join(selected),
        })

    summary = pd.DataFrame(summaries)

    write_csv(
        summary,
        output_dir / "candidate_summary.csv",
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
            "results/final_battery_108_s50"
        ),
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(
            "results/room_reduction_13_candidates"
        ),
    )

    args = parser.parse_args()

    summary = prepare_candidates(
        args.input_dir,
        args.output_dir,
    )

    print(
        summary[
            [
                "candidate",
                "rooms",
                "meetings",
                "preserved_rooms",
                "reassigned_meetings",
                "affected_sections",
            ]
        ].to_string(index=False)
    )

    print(
        f"Opcoes e relatorio: {args.output_dir}"
    )

    print(
        "Ainda nao foram geradas novas perturbacoes."
    )


if __name__ == "__main__":
    main()
