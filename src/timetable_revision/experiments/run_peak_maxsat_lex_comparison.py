
"""Compara RC2 tradicional e lexicografico no caso saturado de 13 salas.

Executar da raiz do repositorio:
    python -m timetable_revision.experiments.run_peak_maxsat_lex_comparison

Nao executa Kernel/Partial Meet e nao altera resultados anteriores.
"""

from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

import pandas as pd

from timetable_revision.application.allocation_revision_pipeline import (
    run_allocation_decision_maxsat_lex_revision,
    run_allocation_decision_maxsat_revision,
)
from timetable_revision.domain.allocation_perturbations import InvalidRoom
from timetable_revision.io.sigaa_dataframe import add_meeting_indices


INPUT_DIR = Path("results/room_reduction_13_peak_single_input")
OUTPUT_DIR = Path("results/peak_maxsat_lex_comparison")

SCENARIO_ID = "peak-room-single-001"
SEED = 999001
EXPECTED_ROOM = "BLOCO 1 - LABORATORIO 3"


def _read_csv(
    filename: str,
    *,
    room_column: bool = False,
) -> pd.DataFrame:
    path = INPUT_DIR / filename

    if not path.is_file():
        raise FileNotFoundError(f"Entrada ausente: {path}")

    dtype = {
        "disciplina": str,
        "turma": str,
    }

    if room_column:
        dtype["sala"] = str

    return pd.read_csv(
        path,
        sep=";",
        encoding="utf-8-sig",
        dtype=dtype,
    )


def _load_inputs():
    sigaa = _read_csv("input_sigaa.csv")
    preferences = _read_csv("input_preferences.csv")
    rooms = _read_csv(
        "input_rooms.csv",
        room_column=True,
    )
    allocations = _read_csv(
        "input_allocations.csv",
        room_column=True,
    )
    scenarios = _read_csv(
        "scenarios.csv",
        room_column=True,
    )

    if (
        len(sigaa) != 108
        or len(allocations) != 210
        or rooms["sala"].nunique() != 13
    ):
        raise ValueError(
            "Entradas nao correspondem a "
            "108 turmas, 210 encontros e 13 salas."
        )

    if len(scenarios) != 1:
        raise ValueError(
            "Esperada exatamente uma perturbacao "
            "no arquivo scenarios.csv."
        )

    scenario = scenarios.iloc[0]

    expected = {
        "scenario_id": SCENARIO_ID,
        "seed": str(SEED),
        "disruption_type": "invalid_room",
        "disciplina": "QXD0007",
        "turma": "02A",
        "sala": EXPECTED_ROOM,
    }

    for field, value in expected.items():
        if str(scenario[field]).strip() != value:
            raise ValueError(
                f"Cenario divergente no campo {field}: "
                f"encontrado={scenario[field]!r}, "
                f"esperado={value!r}"
            )

    if int(scenario["perturbation_index"]) != 1:
        raise ValueError(
            "Esperado perturbation_index = 1."
        )

    perturbations = (
        InvalidRoom(
            course_code=str(scenario["disciplina"]),
            section_code=str(scenario["turma"]),
            room=str(scenario["sala"]),
        ),
    )

    return (
        sigaa,
        preferences,
        rooms,
        allocations,
        perturbations,
    )


def _change_details(
    original: pd.DataFrame,
    revised: pd.DataFrame,
) -> pd.DataFrame:
    keys = [
        "disciplina",
        "turma",
        "meeting_index",
    ]

    if "meeting_index" not in original.columns:
        original = add_meeting_indices(original)

    before = original[
        keys + ["horario", "sala", "docente_atual"]
    ].rename(
        columns={
            "horario": "horario_antes",
            "sala": "sala_antes",
            "docente_atual": "docente_antes",
        }
    )

    after = revised[
        keys + ["horario", "sala", "docente"]
    ].rename(
        columns={
            "horario": "horario_depois",
            "sala": "sala_depois",
            "docente": "docente_depois",
        }
    )

    comparison = before.merge(
        after,
        on=keys,
        how="outer",
        indicator=True,
        validate="one_to_one",
    )

    if not comparison["_merge"].eq("both").all():
        raise AssertionError(
            "Encontros originais e revisados "
            "nao correspondem."
        )

    comparison = comparison.drop(columns="_merge")

    comparison["mudou_horario"] = (
        comparison["horario_antes"]
        != comparison["horario_depois"]
    )

    comparison["mudou_sala"] = (
        comparison["sala_antes"]
        != comparison["sala_depois"]
    )

    comparison["mudou_docente"] = (
        comparison["docente_antes"]
        != comparison["docente_depois"]
    )

    changed = comparison[
        comparison[
            [
                "mudou_horario",
                "mudou_sala",
                "mudou_docente",
            ]
        ].any(axis=1)
    ].copy()

    return (
        changed
        .sort_values(keys)
        .reset_index(drop=True)
    )


def main() -> None:
    if OUTPUT_DIR.exists():
        raise FileExistsError(
            f"A pasta {OUTPUT_DIR} ja existe. "
            "Nenhum resultado sera sobrescrito."
        )

    (
        sigaa,
        preferences,
        rooms,
        allocations,
        perturbations,
    ) = _load_inputs()

    variants = (
        (
            "maxsat-rc2",
            run_allocation_decision_maxsat_revision,
        ),
        (
            "maxsat-rc2-lex",
            run_allocation_decision_maxsat_lex_revision,
        ),
    )

    summaries = []
    outputs = {}

    for name, revision in variants:
        print(f"Executando: {name}", flush=True)

        start = perf_counter()

        result = revision(
            sigaa=sigaa,
            preferences=preferences,
            perturbations=perturbations,
            rooms=rooms,
            original_allocations=allocations,
            max_shift_minutes=None,
        )

        elapsed = perf_counter() - start
        hd = result.hamming_distance

        details = _change_details(
            allocations,
            result.revised_allocations,
        )

        changed_sections = len(
            details[
                ["disciplina", "turma"]
            ].drop_duplicates()
        )

        # Valida a minimalidade conhecida neste cenario.
        if hd.total != 4 or hd.professor_changes != 0:
            raise AssertionError(
                f"{name}: HD ou docentes divergentes: {hd}"
            )

        if result.maxsat_optimal_cost != hd.total:
            raise AssertionError(
                f"{name}: custo primario difere da HD."
            )

        # Confere o detalhamento contra a HD semantica.
        if int(details["mudou_horario"].sum()) != hd.time_changes:
            raise AssertionError(
                f"{name}: diferenca na contagem de horarios."
            )

        if int(details["mudou_sala"].sum()) != hd.room_changes:
            raise AssertionError(
                f"{name}: diferenca na contagem de salas."
            )

        if name == "maxsat-rc2-lex":
            # Uma solucao HD=4 e horarios=0
            # ja foi observada no Partial Meet.
            if (
                hd.time_changes != 0
                or hd.room_changes != 4
            ):
                raise AssertionError(
                    "Lexicografico nao atingiu "
                    "HD=4, horarios=0, salas=4: "
                    f"{hd}"
                )

            if (
                result.maxsat_secondary_optimal_cost
                != hd.time_changes
            ):
                raise AssertionError(
                    "Custo secundario difere "
                    "das mudancas temporais."
                )

            # Uma crenca temporal por encontro.
            # M = numero de encontros + 1.
            expected_weighted_cost = (
                (len(allocations) + 1) * hd.total
                + hd.time_changes
            )

            if (
                result.maxsat_weighted_cost
                != expected_weighted_cost
            ):
                raise AssertionError(
                    "Custo ponderado inesperado."
                )

        summaries.append(
            {
                "scenario_id": SCENARIO_ID,
                "seed": SEED,
                "algorithm": name,
                "perturbation_type": "invalid_room",
                "perturbation_count": 1,
                "max_shift_minutes": "unrestricted",
                "status": "solved",
                "runtime_seconds": elapsed,
                "total_changes": hd.total,
                "professor_changes": hd.professor_changes,
                "time_changes": hd.time_changes,
                "room_changes": hd.room_changes,
                "changed_sections": changed_sections,
                "maxsat_optimal_cost": result.maxsat_optimal_cost,
                "maxsat_secondary_optimal_cost": (
                    result.maxsat_secondary_optimal_cost
                ),
                "maxsat_weighted_cost": result.maxsat_weighted_cost,
            }
        )

        outputs[name] = (
            result.revised_allocations,
            details,
        )

        print(
            f"  HD={hd.total}, "
            f"horarios={hd.time_changes}, "
            f"salas={hd.room_changes}, "
            f"turmas={changed_sections}, "
            f"tempo={elapsed:.3f}s",
            flush=True,
        )

    # Grava somente depois de validar as duas execucoes.
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=False,
    )

    summary = pd.DataFrame(summaries)

    summary.to_csv(
        OUTPUT_DIR / "summary.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    for name, (revised, details) in outputs.items():
        revised.to_csv(
            OUTPUT_DIR / f"{name}_revised_allocations.csv",
            sep=";",
            index=False,
            encoding="utf-8-sig",
        )

        details.to_csv(
            OUTPUT_DIR / f"{name}_changes.csv",
            sep=";",
            index=False,
            encoding="utf-8-sig",
        )

    # Identifica exatamente os dados usados.
    input_files = (
        "input_sigaa.csv",
        "input_preferences.csv",
        "input_rooms.csv",
        "input_allocations.csv",
        "scenarios.csv",
    )

    manifest = {
        "scenario_id": SCENARIO_ID,
        "seed": SEED,
        "original_room": EXPECTED_ROOM,
        "max_shift_minutes": None,
        "objective_lex": [
            "min_hamming_distance",
            "min_time_changes",
        ],
        "inputs_sha256": {
            filename: sha256(
                (INPUT_DIR / filename).read_bytes()
            ).hexdigest()
            for filename in input_files
        },
    }

    (OUTPUT_DIR / "manifest.json").write_text(
        json.dumps(
            manifest,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("\n=== COMPARACAO ===")
    print(summary.to_string(index=False))

    print(
        f"\nResultados gravados em: {OUTPUT_DIR}"
    )


if __name__ == "__main__":
    main()
