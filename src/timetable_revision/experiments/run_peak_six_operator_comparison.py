"""Compara os seis operadores no mesmo cenario real de 13 salas.

Executar da raiz do projeto:
    python -m timetable_revision.experiments.run_peak_six_operator_comparison

Utiliza as entradas do cenario de saturacao e a validacao compartilhada.
Nao modifica dados nem resultados anteriores.
"""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

import pandas as pd

from timetable_revision.application.allocation_reiter_lex_pipeline import (
    run_allocation_decision_reiter_kernel_lex_revision,
    run_allocation_decision_reiter_partial_meet_lex_revision,
)
from timetable_revision.application.allocation_revision_pipeline import (
    run_allocation_decision_maxsat_lex_revision,
    run_allocation_decision_maxsat_revision,
    run_allocation_decision_reiter_kernel_revision,
    run_allocation_decision_reiter_partial_meet_revision,
)
from timetable_revision.domain.allocation_perturbations import InvalidRoom
from timetable_revision.experiments.validation import _change_details


INPUT_DIR = Path("results/room_reduction_13_peak_single_input")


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


OUTPUT_DIR = Path("results/peak_six_operator_comparison")

# Ordem A/B por paradigma. Todos executam a mesma formulacao.
VARIANTS = (
    (
        "kernel-reiter",
        "kernel",
        False,
        run_allocation_decision_reiter_kernel_revision,
    ),
    (
        "kernel-reiter-lex",
        "kernel",
        True,
        run_allocation_decision_reiter_kernel_lex_revision,
    ),
    (
        "partial-meet-reiter",
        "partial-meet",
        False,
        run_allocation_decision_reiter_partial_meet_revision,
    ),
    (
        "partial-meet-reiter-lex",
        "partial-meet",
        True,
        run_allocation_decision_reiter_partial_meet_lex_revision,
    ),
    (
        "maxsat-rc2",
        "maxsat",
        False,
        run_allocation_decision_maxsat_revision,
    ),
    (
        "maxsat-rc2-lex",
        "maxsat",
        True,
        run_allocation_decision_maxsat_lex_revision,
    ),
)


def main() -> None:

    global OUTPUT_DIR

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--check-only",
        action="store_true",
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Nova pasta para os resultados.",
    )

    args = parser.parse_args()

    if args.check_only:

        sigaa, preferences, rooms, allocations, perturbations = (
            _load_inputs()
        )

        print("Cenario:", SCENARIO_ID)
        print("Seed:", SEED)
        print("Turmas:", len(sigaa))
        print("Encontros:", len(allocations))
        print("Salas:", rooms["sala"].nunique())
        print("Perturbacoes:", len(perturbations))
        print("Configuracoes:", len(VARIANTS))
        print("Entradas experimentais: OK")
        print("Nenhum operador foi executado.")

        return

    if args.output_dir is None:

        parser.error(
            "--output-dir e obrigatorio "
            "para executar o experimento."
        )

    historical = OUTPUT_DIR.resolve()
    requested = args.output_dir.resolve()

    if (
        requested == historical
        or historical in requested.parents
    ):

        parser.error(
            "A pasta historica esta protegida."
        )

    OUTPUT_DIR = requested

    if OUTPUT_DIR.exists():
        raise FileExistsError(
            f"Pasta de saida existente: {OUTPUT_DIR}. "
            "Nenhum resultado sera sobrescrito."
        )

    sigaa, preferences, rooms, allocations, perturbations = (
        _load_inputs()
    )

    summary_rows = []
    outputs = {}

    for name, family, lex, function in VARIANTS:
        print(f"Executando: {name}", flush=True)

        start = perf_counter()

        result = function(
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

        # O RC2 anterior demonstrou HD minima = 4
        # neste cenario.
        if hd.total != 4 or hd.professor_changes != 0:
            raise AssertionError(
                f"{name}: HD ou alteracoes de professor "
                f"inesperadas: {hd}"
            )

        # Confere as alteracoes reais na grade
        # contra a distancia semantica calculada.
        if (
            int(details["mudou_horario"].sum())
            != hd.time_changes
            or int(details["mudou_sala"].sum())
            != hd.room_changes
        ):
            raise AssertionError(
                f"{name}: diferenca entre o detalhamento "
                "e a HD semantica."
            )

        # Ja existe solucao viavel com HD=4 e
        # nenhuma mudanca de horario.
        # Portanto, esse e o otimo lexicografico.
        if lex and (
            hd.time_changes != 0
            or hd.room_changes != 4
        ):
            raise AssertionError(
                f"{name}: esperado HD=4, horarios=0 "
                f"e salas=4; obtido {hd}."
            )

        # As duas variantes RC2 retornam custos proprios.
        if family == "maxsat":
            if result.maxsat_optimal_cost != hd.total:
                raise AssertionError(
                    f"{name}: custo RC2 difere da HD."
                )

            if lex:
                if (
                    result.maxsat_secondary_optimal_cost
                    != hd.time_changes
                ):
                    raise AssertionError(
                        "Custo secundario RC2 difere "
                        "das mudancas de horario."
                    )

                expected_weighted = (
                    (len(allocations) + 1) * hd.total
                    + hd.time_changes
                )
            else:
                expected_weighted = hd.total

            if (
                result.maxsat_weighted_cost
                != expected_weighted
            ):
                raise AssertionError(
                    f"{name}: custo ponderado inesperado."
                )

        else:
            if result.maxsat_optimal_cost is not None:
                raise AssertionError(
                    f"{name}: operador Reiter reportou "
                    "custo de MaxSAT."
                )

        summary_rows.append({
            "scenario_id": SCENARIO_ID,
            "seed": SEED,
            "algorithm": name,
            "family": family,
            "objective": (
                "HD+time_lex" if lex else "HD"
            ),
            "max_shift_minutes": "unrestricted",
            "status": "solved",
            "runtime_seconds": elapsed,
            "total_changes": hd.total,
            "professor_changes": hd.professor_changes,
            "time_changes": hd.time_changes,
            "room_changes": hd.room_changes,
            "changed_sections": changed_sections,
            "maxsat_optimal_cost": (
                result.maxsat_optimal_cost
            ),
            "maxsat_secondary_optimal_cost": (
                result.maxsat_secondary_optimal_cost
            ),
            "maxsat_weighted_cost": (
                result.maxsat_weighted_cost
            ),
        })

        outputs[name] = (
            result.revised_allocations,
            details,
        )

        print(
            f"  HD={hd.total}; "
            f"horarios={hd.time_changes}; "
            f"salas={hd.room_changes}; "
            f"turmas={changed_sections}; "
            f"tempo={elapsed:.3f}s",
            flush=True,
        )

    # Comparacao A x B para cada paradigma.
    by_name = {
        row["algorithm"]: row
        for row in summary_rows
    }

    pairs = (
        (
            "kernel",
            "kernel-reiter",
            "kernel-reiter-lex",
        ),
        (
            "partial-meet",
            "partial-meet-reiter",
            "partial-meet-reiter-lex",
        ),
        (
            "maxsat",
            "maxsat-rc2",
            "maxsat-rc2-lex",
        ),
    )

    comparison_rows = []

    for family, a_name, b_name in pairs:
        a = by_name[a_name]
        b = by_name[b_name]

        if a["total_changes"] != b["total_changes"]:
            raise AssertionError(
                f"{family}: a HD mudou entre A e B."
            )

        if b["time_changes"] > a["time_changes"]:
            raise AssertionError(
                f"{family}: a politica lexicografica "
                "piorou os horarios."
            )

        comparison_rows.append({
            "family": family,
            "algorithm_A": a_name,
            "algorithm_B": b_name,
            "hd_A": a["total_changes"],
            "hd_B": b["total_changes"],
            "time_changes_A": a["time_changes"],
            "time_changes_B": b["time_changes"],
            "room_changes_A": a["room_changes"],
            "room_changes_B": b["room_changes"],
            "changed_sections_A": (
                a["changed_sections"]
            ),
            "changed_sections_B": (
                b["changed_sections"]
            ),
            "runtime_seconds_A": (
                a["runtime_seconds"]
            ),
            "runtime_seconds_B": (
                b["runtime_seconds"]
            ),
        })

    # So grava arquivos depois de todas as
    # execucoes e verificacoes serem concluidas.
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=False,
    )

    summary = pd.DataFrame(summary_rows)
    comparison = pd.DataFrame(comparison_rows)

    summary.to_csv(
        OUTPUT_DIR / "summary.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    comparison.to_csv(
        OUTPUT_DIR / "comparison_A_vs_B.csv",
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

    # Registro dos arquivos usados para reproducao.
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
        "max_shift_minutes": None,
        "objectives": {
            "A": [
                "min_hamming_distance",
            ],
            "B": [
                "min_hamming_distance",
                "min_time_changes",
            ],
        },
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

    print("\n=== RESUMO DAS SEIS CONFIGURACOES ===")
    print(summary.to_string(index=False))

    print("\n=== COMPARACAO A x B ===")
    print(comparison.to_string(index=False))

    print(
        f"\nResultados salvos em: {OUTPUT_DIR}"
    )


if __name__ == "__main__":
    main()
