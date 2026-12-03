
"""Estudo controlado de disponibilidade de salas.

Compara seis configuracoes de revisao em dois dominios:
R13: dominio original de 13 salas.
R14: mesmo dominio acrescido de uma sala.

Preserva as alocacoes originais e as perturbacoes.
Reutiliza a instrumentacao e a validacao do Estudo III.
"""

import argparse
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import mkdtemp
from time import perf_counter
import traceback

import pandas as pd


from timetable_revision.application.allocation_revision_pipeline import (
    build_room_decision_candidates,
    _validate_room_inputs,
)


from timetable_revision.revision.base import (
    UnrevisableBeliefBaseError,
)

from timetable_revision.sat.pysat_oracle import (
    PySATOracle,
)

from timetable_revision.experiments import registry, persistence, metrics as experiment_metrics, validation
from timetable_revision.experiments.persistence import read_csv
from timetable_revision.experiments.scenario_io import read_saved_scenarios


# ============================================================
# Protocolo experimental
# ============================================================

MODULE = (
    "timetable_revision.experiments."
    "run_room_availability_battery"
)

INPUT_ROOT = Path(
    "results/room_availability_controlled_input"
)

OUTPUT_ROOT = Path(
    "results/room_availability_controlled_result"
)

TIMEOUT_SECONDS = 300
SELECTION_SEED = 2026112504

ADDITIONAL_ROOM = "BLOCO 2 - SALA 1"

CONDITIONS = {
    "R13": 13,
    "R14": 14,
}

INPUT_FILES = registry.INPUT_FILES
VARIANTS = registry.VARIANTS
PAIRS = registry.PAIRS

# ID, seed, disciplina, turma, sala, etapa
SELECTION = (
    (
        "peak-room-single-001",
        999001,
        "QXD0007",
        "02A",
        "BLOCO 1 - LABORATORIO 3",
        1,
    ),
    (
        "peak-room-single-002",
        999002,
        "QXD0259",
        "01A",
        "BLOCO 4 - SALA 3",
        2,
    ),
    (
        "peak-room-single-003",
        999003,
        "QXD0245",
        "01A",
        "BLOCO 3 - SALA 1",
        2,
    ),
)

# Ordem fixada antes das execucoes.
# Alterna a ordem das condicoes no segundo cenario
# para reduzir a associacao entre condicao e ordem.
CONDITION_ORDER = {
    "peak-room-single-001": ("R13", "R14"),
    "peak-room-single-002": ("R14", "R13"),
    "peak-room-single-003": ("R13", "R14"),
}


# ============================================================
# Entradas e validacao
# ============================================================

def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()




def load_inputs(condition: str):
    folder = INPUT_ROOT / condition

    for filename in INPUT_FILES:
        if not (folder / filename).is_file():
            raise FileNotFoundError(
                folder / filename
            )

    sigaa = read_csv(
        folder / "input_sigaa.csv"
    )

    preferences = read_csv(
        folder / "input_preferences.csv"
    )

    rooms = read_csv(
        folder / "input_rooms.csv"
    )

    allocations = read_csv(
        folder / "input_allocations.csv"
    )

    if (
        "docente_atual" not in allocations.columns
        and "docente" in allocations.columns
    ):
        allocations = allocations.rename(
            columns={
                "docente": "docente_atual"
            }
        )

    assert len(sigaa) == 108
    assert len(allocations) == 210

    expected_rooms = CONDITIONS[condition]

    assert len(rooms) == expected_rooms
    assert rooms["sala"].is_unique

    assert not allocations.duplicated(
        [
            "disciplina",
            "turma",
            "meeting_index",
        ]
    ).any()

    assert _validate_room_inputs(
        allocations,
        rooms,
    )

    loaded = read_saved_scenarios(
        folder / "scenarios.csv"
    )

    scenario_map = {
        scenario.scenario_id: scenario
        for scenario in loaded
    }

    assert len(loaded) == len(SELECTION)
    assert len(scenario_map) == len(SELECTION)

    for (
        scenario_id,
        seed,
        course,
        section,
        room,
        stage,
    ) in SELECTION:

        scenario = scenario_map[scenario_id]

        assert scenario.seed == seed

        assert (
            scenario.disruption_type
            == "invalid_room"
        )

        assert len(scenario.perturbations) == 1

        perturbation = scenario.perturbations[0]

        assert perturbation.course_code == course
        assert perturbation.section_code == section
        assert perturbation.room == room

        affected = allocations[
            (allocations["disciplina"] == course)
            & (allocations["turma"] == section)
        ]

        assert len(affected) == 2

        assert affected["sala"].eq(room).all()

        assert set(affected["horario"]) == {
            "SEG 15:30-17:30",
            "TER 15:30-17:30",
        }

    return (
        sigaa,
        preferences,
        rooms,
        allocations,
        scenario_map,
    )


def validate_protocol() -> None:

    for filename in INPUT_FILES:

        identical = (
            digest(
                INPUT_ROOT / "R13" / filename
            )
            == digest(
                INPUT_ROOT / "R14" / filename
            )
        )

        assert identical == (
            filename != "input_rooms.csv"
        ), filename

    rooms_by_condition = {}

    for condition, expected_rooms in CONDITIONS.items():

        (
            sigaa,
            preferences,
            rooms,
            allocations,
            scenarios,
        ) = load_inputs(condition)

        room_names = set(rooms["sala"])

        rooms_by_condition[condition] = rooms

        candidates = build_room_decision_candidates(
            allocations,
            rooms,
        )

        assert len(candidates) == (
            210 * expected_rooms
        )

        assert not candidates.duplicated(
            [
                "disciplina",
                "turma",
                "meeting_index",
                "sala",
            ]
        ).any()

        counts = candidates.groupby(
            [
                "disciplina",
                "turma",
                "meeting_index",
            ]
        )["sala"].nunique()

        assert len(counts) == 210

        assert counts.eq(expected_rooms).all()

        assert set(candidates["sala"]) == room_names

        if condition == "R14":

            additional_candidates = candidates[
                candidates["sala"] == ADDITIONAL_ROOM
            ]

            assert len(additional_candidates) == 210

            assert ADDITIONAL_ROOM not in set(
                allocations["sala"]
            )

        print(
            f"{condition}: "
            f"turmas={len(sigaa)} | "
            f"encontros={len(allocations)} | "
            f"salas={expected_rooms} | "
            f"candidatos_sala={len(candidates)} | "
            f"cenarios={len(scenarios)}"
        )

    r13 = rooms_by_condition["R13"]
    r14 = rooms_by_condition["R14"]

    assert (
        set(r14["sala"]) - set(r13["sala"])
        == {ADDITIONAL_ROOM}
    )

    common = r14[
        r14["sala"].isin(r13["sala"])
    ]

    pd.testing.assert_frame_equal(
        r13.sort_values("sala").reset_index(drop=True),
        common.sort_values("sala").reset_index(drop=True),
    )

    print(
        "Entradas e dominio de candidatos: OK"
    )


# ============================================================
# Manifesto e reprodutibilidade
# ============================================================

def build_manifest() -> dict:

    source_root = Path(
        __file__
    ).resolve().parents[1]

    return {
        "study": "controlled_room_availability",
        "selection_seed": SELECTION_SEED,
        "selection": [
            {
                "scenario_id": scenario_id,
                "seed": seed,
                "course": course,
                "section": section,
                "invalid_room": room,
                "stage": stage,
                "perturbation_count": 1,
                "directly_invalidated_beliefs": 2,
            }
            for (
                scenario_id,
                seed,
                course,
                section,
                room,
                stage,
            ) in SELECTION
        ],
        "conditions": CONDITIONS,
        "condition_order": {
            key: list(value)
            for key, value in CONDITION_ORDER.items()
        },
        "additional_room": ADDITIONAL_ROOM,
        "original_sections": 108,
        "original_meetings": 210,
        "original_beliefs": 528,
        "timeout_seconds": TIMEOUT_SECONDS,
        "timeout_scope": "subprocess_wall_clock",
        "execution_mode": "sequential",
        "max_shift_minutes": None,
        "algorithms": list(VARIANTS),
        "objectives": {
            "A": ["min_hamming_distance"],
            "B": [
                "min_hamming_distance",
                "min_time_changes",
            ],
        },
        "python_version": sys.version,
        "python_sat_version": version("python-sat"),
        "pandas_version": pd.__version__,
        "platform": platform.platform(),
        "inputs_sha256": {
            condition: {
                filename: digest(
                    INPUT_ROOT / condition / filename
                )
                for filename in INPUT_FILES
            }
            for condition in CONDITIONS
        },
        "source_sha256": {
            path.relative_to(
                source_root
            ).as_posix(): digest(path)
            for path in sorted(
                source_root.rglob("*.py")
            )
        },
    }


def initialize_output() -> None:

    manifest = build_manifest()

    path = OUTPUT_ROOT / "manifest.json"

    if path.is_file():

        previous = persistence.load_json(path)

        if previous != manifest:
            raise RuntimeError(
                "Manifesto divergente. "
                "O codigo, as entradas, o ambiente "
                "ou o protocolo foram modificados."
            )

    else:

        if OUTPUT_ROOT.exists() and any(
            OUTPUT_ROOT.iterdir()
        ):
            raise RuntimeError(
                "Diretorio de resultados sem "
                "manifesto valido."
            )

        persistence.atomic_json(
            path,
            manifest,
        )

    persistence.atomic_csv(
        OUTPUT_ROOT / "selection.csv",
        pd.DataFrame(
            manifest["selection"]
        ),
    )


# ============================================================
# Worker independente
# ============================================================

def worker(
    condition: str,
    scenario_id: str,
    algorithm: str,
    attempt_dir: Path,
) -> None:

    (
        sigaa,
        preferences,
        rooms,
        allocations,
        scenario_map,
    ) = load_inputs(condition)

    scenario = scenario_map[scenario_id]

    family, objective, revision = VARIANTS[
        algorithm
    ]

    payload = {
        **experiment_metrics.empty_metrics(),
        "status": "error",
        "error_message": None,
        "additional_changes": None,
    }

    PySATOracle.reset_global_metrics()

    start = perf_counter()
    runtime = None

    try:

        result = revision(
            sigaa=sigaa,
            preferences=preferences,
            perturbations=scenario.perturbations,
            rooms=rooms,
            original_allocations=allocations,
            max_shift_minutes=None,
        )

        runtime = perf_counter() - start

        sat_metrics = experiment_metrics.collect_metrics(
            family,
            runtime,
        )

        metrics, details = (
            validation.validate_and_collect_solution(
                result=result,
                allocations=allocations,
                scenario=scenario,
                family=family,
                objective=objective,
            )
        )

        persistence.atomic_csv(
            attempt_dir / "solution_revised.csv",
            result.revised_allocations,
        )

        persistence.atomic_csv(
            attempt_dir / "solution_sigaa.csv",
            result.revised_sigaa,
        )

        persistence.atomic_csv(
            attempt_dir / "changes.csv",
            details,
        )

        payload.update(sat_metrics)
        payload.update(metrics)

        payload["runtime_seconds"] = runtime

        payload["additional_changes"] = (
            metrics["total_changes"] - 2
        )

        payload["status"] = "solved"

    except UnrevisableBeliefBaseError as error:

        if runtime is None:
            runtime = perf_counter() - start

        payload.update(
            experiment_metrics.collect_metrics(
                family,
                runtime,
            )
        )

        payload["runtime_seconds"] = runtime
        payload["status"] = "unrevisable"

        payload["error_message"] = (
            f"{type(error).__name__}: {error}"
        )

        traceback.print_exc()

    except Exception as error:

        if runtime is None:
            runtime = perf_counter() - start

        payload.update(
            experiment_metrics.collect_metrics(
                family,
                runtime,
            )
        )

        payload["runtime_seconds"] = runtime
        payload["status"] = "error"

        payload["error_message"] = (
            f"{type(error).__name__}: {error}"
        )

        traceback.print_exc()

    persistence.atomic_json(
        attempt_dir / "worker_result.json",
        payload,
    )


# ============================================================
# Controle de subprocessos
# ============================================================

def result_path(
    condition,
    scenario_id,
    algorithm,
) -> Path:

    return (
        OUTPUT_ROOT
        / condition
        / scenario_id
        / algorithm
        / "result.json"
    )


def execute_job(
    condition: str,
    scenario,
    algorithm: str,
    stage: int,
) -> dict:

    scenario_id = scenario.scenario_id

    destination = result_path(
        condition,
        scenario_id,
        algorithm,
    )

    if destination.is_file():

        previous = persistence.load_json(
            destination
        )

        print(
            f"Ja registrado: "
            f"{condition} | "
            f"{scenario_id} | "
            f"{algorithm} | "
            f"{previous['status']}",
            flush=True,
        )

        return previous

    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    attempt_dir = Path(
        mkdtemp(
            prefix="attempt_",
            dir=destination.parent,
        )
    ).resolve()

    family, objective, _ = VARIANTS[algorithm]

    row = {
        "condition": condition,
        "room_count": CONDITIONS[condition],
        "scenario_id": scenario_id,
        "seed": scenario.seed,
        "stage": stage,
        "algorithm": algorithm,
        "family": family,
        "objective": objective,
        "perturbation_type": (
            scenario.disruption_type
        ),
        "perturbation_count": 1,
        "directly_invalidated_beliefs": 2,
        "max_shift_minutes": None,
        "timeout_seconds": TIMEOUT_SECONDS,
        "status": "error",
        "wall_seconds": None,
        "additional_changes": None,
        "error_message": None,
        "attempt_directory": (
            attempt_dir.relative_to(
                OUTPUT_ROOT.resolve()
            ).as_posix()
        ),
        **experiment_metrics.empty_metrics(),
    }

    command = [
        sys.executable,
        "-u",
        "-m",
        MODULE,
        "--worker",
        condition,
        scenario_id,
        algorithm,
        str(attempt_dir),
    ]

    print(
        f"\nExecutando: {condition} | "
        f"{scenario_id} | {algorithm}",
        flush=True,
    )

    start = perf_counter()

    try:

        with (
            attempt_dir / "execution.log"
        ).open("wb") as log:

            completed = subprocess.run(
                command,
                stdout=log,
                stderr=subprocess.STDOUT,
                timeout=TIMEOUT_SECONDS,
                check=False,
            )

        row["wall_seconds"] = (
            perf_counter() - start
        )

        payload_path = (
            attempt_dir / "worker_result.json"
        )

        if (
            completed.returncode == 0
            and payload_path.is_file()
        ):

            payload = persistence.load_json(
                payload_path
            )

            if payload["status"] not in (
                "solved",
                "unrevisable",
                "error",
            ):
                raise ValueError(
                    "Status invalido do worker."
                )

            row.update(payload)

        else:

            row["status"] = "error"

            row["error_message"] = (
                "Worker nao concluiu corretamente. "
                f"Return code: {completed.returncode}. "
                "Consulte execution.log."
            )

    except subprocess.TimeoutExpired:

        row["wall_seconds"] = (
            perf_counter() - start
        )

        row["status"] = "timeout"

        row["error_message"] = (
            f"Limite de {TIMEOUT_SECONDS}s excedido."
        )

    except Exception as error:

        row["wall_seconds"] = (
            perf_counter() - start
        )

        row["status"] = "error"

        row["error_message"] = (
            f"{type(error).__name__}: {error}"
        )

    persistence.atomic_json(
        destination,
        row,
    )

    print(
        f"  status={row['status']} | "
        f"HD={row['total_changes']} | "
        f"horarios={row['time_changes']} | "
        f"adicionais={row['additional_changes']} | "
        f"wall={row['wall_seconds']:.3f}s",
        flush=True,
    )

    return row


# ============================================================
# Consolidacao
# ============================================================

def collect_saved_rows() -> list[dict]:

    rows = []

    for (
        scenario_id,
        _,
        _,
        _,
        _,
        _,
    ) in SELECTION:

        for condition in CONDITION_ORDER[
            scenario_id
        ]:

            for algorithm in VARIANTS:

                path = result_path(
                    condition,
                    scenario_id,
                    algorithm,
                )

                if path.is_file():

                    rows.append(
                        persistence.load_json(path)
                    )

    return rows


def is_solved(row) -> bool:

    return (
        row is not None
        and row["status"] == "solved"
    )


def build_audit(rows: list[dict]) -> pd.DataFrame:

    audit = []

    for (
        scenario_id,
        _,
        _,
        _,
        _,
        stage,
    ) in SELECTION:

        for condition in CONDITIONS:

            current = {
                row["algorithm"]: row
                for row in rows
                if (
                    row["scenario_id"] == scenario_id
                    and row["condition"] == condition
                )
            }

            if not current:
                continue

            solved = [
                row
                for row in current.values()
                if is_solved(row)
            ]

            lex_solved = [
                row
                for row in solved
                if row["objective"] == "B"
            ]

            hd_values = {
                row["total_changes"]
                for row in solved
            }

            lex_values = {
                (
                    row["total_changes"],
                    row["time_changes"],
                )
                for row in lex_solved
            }

            base = {
                "condition": condition,
                "scenario_id": scenario_id,
                "stage": stage,
            }

            audit.append({
                **base,
                "check": "common_primary_optimum",
                "status": (
                    "not_comparable"
                    if len(solved) < 2
                    else (
                        "ok"
                        if len(hd_values) == 1
                        else "divergence"
                    )
                ),
                "details": str(sorted(hd_values)),
            })

            audit.append({
                **base,
                "check": "common_lex_optimum",
                "status": (
                    "not_comparable"
                    if len(lex_solved) < 2
                    else (
                        "ok"
                        if len(lex_values) == 1
                        else "divergence"
                    )
                ),
                "details": str(sorted(lex_values)),
            })

            feasibility = [
                row["status"]
                for row in current.values()
                if row["status"] in (
                    "solved",
                    "unrevisable",
                )
            ]

            audit.append({
                **base,
                "check": "feasibility_consistency",
                "status": (
                    "not_comparable"
                    if len(feasibility) < 2
                    else (
                        "ok"
                        if len(set(feasibility)) == 1
                        else "divergence"
                    )
                ),
                "details": str(feasibility),
            })

            # Comparacoes entre objetivos A e B.
            for family, a_name, b_name in PAIRS:

                a = current.get(a_name)
                b = current.get(b_name)

                comparable = (
                    is_solved(a)
                    and is_solved(b)
                )

                if comparable:

                    valid = (
                        a["total_changes"]
                        == b["total_changes"]
                        and b["time_changes"]
                        <= a["time_changes"]
                    )

                    details = (
                        f"A=({a['total_changes']},"
                        f"{a['time_changes']}), "
                        f"B=({b['total_changes']},"
                        f"{b['time_changes']})"
                    )

                    status = (
                        "ok"
                        if valid
                        else "divergence"
                    )

                    gain = (
                        a["time_changes"]
                        - b["time_changes"]
                    )

                else:

                    status = "not_comparable"
                    details = "Par A/B incompleto"
                    gain = None

                audit.append({
                    **base,
                    "check": f"paired_A_B_{family}",
                    "status": status,
                    "details": details,
                    "time_changes_avoided": gain,
                })

            # Verifica as previsoes teoricas.
            # Resultados divergentes sao preservados.
            for row in solved:

                if condition == "R13":

                    valid = (
                        row["total_changes"] >= 4
                    )

                    expected = "HD >= 4"

                else:

                    valid = (
                        row["total_changes"] == 2
                        and row["time_changes"] == 0
                        and row["room_changes"] == 2
                        and row["professor_changes"] == 0
                    )

                    expected = "HD=2, T=0, R=2, P=0"

                audit.append({
                    **base,
                    "check": (
                        "theoretical_prediction_"
                        + row["algorithm"]
                    ),
                    "status": (
                        "ok"
                        if valid
                        else "divergence"
                    ),
                    "details": (
                        f"Esperado: {expected}; "
                        f"observado: "
                        f"HD={row['total_changes']}, "
                        f"T={row['time_changes']}, "
                        f"R={row['room_changes']}, "
                        f"P={row['professor_changes']}"
                    ),
                })

    return pd.DataFrame(audit)


# ============================================================
# Comparacao pareada R13 x R14
# ============================================================

def build_room_comparison(
    rows: list[dict],
) -> pd.DataFrame:

    indexed = {
        (
            row["condition"],
            row["scenario_id"],
            row["algorithm"],
        ): row
        for row in rows
    }

    metrics = (
        "total_changes",
        "additional_changes",
        "time_changes",
        "room_changes",
        "professor_changes",
        "changed_sections",
        "runtime_seconds",
        "wall_seconds",
        "sat_solve_calls",
        "sat_sat_results",
        "sat_unsat_results",
        "sat_core_extractions",
        "sat_core_literals_total",
        "sat_max_core_size",
        "sat_oracle_seconds",
        "non_oracle_seconds",
        "cnf_clauses",
        "cnf_variables",
    )

    comparison = []

    for (
        scenario_id,
        _,
        _,
        _,
        _,
        stage,
    ) in SELECTION:

        for algorithm in VARIANTS:

            a = indexed.get(
                ("R13", scenario_id, algorithm)
            )

            b = indexed.get(
                ("R14", scenario_id, algorithm)
            )

            if a is None and b is None:
                continue

            comparable = (
                is_solved(a)
                and is_solved(b)
            )

            item = {
                "scenario_id": scenario_id,
                "algorithm": algorithm,
                "stage": stage,
                "status_R13": (
                    a["status"] if a else "pending"
                ),
                "status_R14": (
                    b["status"] if b else "pending"
                ),
                "comparable": comparable,
                "monotonicity_check": (
                    "not_comparable"
                ),
            }

            if comparable:

                hd13 = a["total_changes"]
                hd14 = b["total_changes"]

                if a["objective"] == "B":

                    optimum13 = (
                        hd13,
                        a["time_changes"],
                    )

                    optimum14 = (
                        hd14,
                        b["time_changes"],
                    )

                    valid = optimum14 <= optimum13

                else:

                    valid = hd14 <= hd13

                item["monotonicity_check"] = (
                    "ok"
                    if valid
                    else "divergence"
                )

            elif (
                is_solved(a)
                and b is not None
                and b["status"] == "unrevisable"
            ):

                # Ampliar o dominio nao deveria
                # eliminar uma solucao viavel.
                item["monotonicity_check"] = (
                    "divergence"
                )

            for metric in metrics:

                value13 = (
                    a.get(metric)
                    if is_solved(a)
                    else None
                )

                value14 = (
                    b.get(metric)
                    if is_solved(b)
                    else None
                )

                item[f"{metric}_R13"] = value13
                item[f"{metric}_R14"] = value14

                item[f"{metric}_delta_R14_R13"] = (
                    value14 - value13
                    if (
                        comparable
                        and value13 is not None
                        and value14 is not None
                    )
                    else None
                )

            comparison.append(item)

    return pd.DataFrame(comparison)


def refresh_summaries():

    rows = collect_saved_rows()

    summary = pd.DataFrame(rows)

    audit = build_audit(rows)

    comparison = build_room_comparison(rows)

    persistence.atomic_csv(
        OUTPUT_ROOT / "summary.csv",
        summary,
    )

    persistence.atomic_csv(
        OUTPUT_ROOT / "audit.csv",
        audit,
    )

    persistence.atomic_csv(
        OUTPUT_ROOT / "comparison_R13_R14.csv",
        comparison,
    )

    return summary, audit, comparison


# ============================================================
# Interface principal
# ============================================================

def main() -> None:

    global OUTPUT_ROOT

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--stage",
        type=int,
        choices=(1, 2),
        default=1,
    )

    parser.add_argument(
        "--check-only",
        action="store_true",
    )

    parser.add_argument(
        "--worker",
        nargs=4,
        help=argparse.SUPPRESS,
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Pasta separada para novas execucoes.",
    )

    args = parser.parse_args()

    if args.worker is not None:

        condition, scenario_id, algorithm, folder = (
            args.worker
        )

        worker(
            condition,
            scenario_id,
            algorithm,
            Path(folder),
        )

        return


    if args.output_dir is None:

        if not args.check_only:
            parser.error(
                "--output-dir e obrigatorio "
                "para executar os experimentos."
            )

    else:

        historical = OUTPUT_ROOT.resolve()
        requested = args.output_dir.resolve()

        if (
            requested == historical
            or historical in requested.parents
        ):

            parser.error(
                "A pasta historica esta protegida. "
                "Escolha outra pasta de saida."
            )

        OUTPUT_ROOT = requested

    print("=== PROTOCOLO EXPERIMENTAL ===")

    validate_protocol()

    print(f"Sala adicional: {ADDITIONAL_ROOM}")
    print(f"Configuracoes: {len(VARIANTS)}")
    print(f"Timeout: {TIMEOUT_SECONDS}s")
    print("Janela temporal: irrestrita")

    if args.check_only:

        print(
            "\nNenhum operador foi executado."
        )

        return

    initialize_output()

    if args.stage == 2:

        missing = [
            (condition, scenario_id, algorithm)
            for (
                scenario_id,
                _,
                _,
                _,
                _,
                stage,
            ) in SELECTION
            if stage == 1
            for condition in CONDITIONS
            for algorithm in VARIANTS
            if not result_path(
                condition,
                scenario_id,
                algorithm,
            ).is_file()
        ]

        if missing:
            raise RuntimeError(
                "Conclua a etapa 1 antes da etapa 2."
            )

    scenarios_by_condition = {
        condition: load_inputs(condition)[4]
        for condition in CONDITIONS
    }

    selected = [
        item
        for item in SELECTION
        if item[5] == args.stage
    ]

    expected_runs = (
        len(selected)
        * len(CONDITIONS)
        * len(VARIANTS)
    )

    print(
        f"\nEtapa {args.stage}: "
        f"{expected_runs} execucoes previstas."
    )

    for (
        scenario_id,
        _,
        _,
        _,
        _,
        stage,
    ) in selected:

        for condition in CONDITION_ORDER[
            scenario_id
        ]:

            scenario = scenarios_by_condition[
                condition
            ][scenario_id]

            for algorithm in VARIANTS:

                execute_job(
                    condition=condition,
                    scenario=scenario,
                    algorithm=algorithm,
                    stage=stage,
                )

                refresh_summaries()

    summary, audit, comparison = (
        refresh_summaries()
    )

    print("\n=== RESUMO ACUMULADO ===")

    columns = [
        "condition",
        "scenario_id",
        "algorithm",
        "status",
        "runtime_seconds",
        "total_changes",
        "additional_changes",
        "time_changes",
        "room_changes",
        "sat_solve_calls",
        "sat_max_core_size",
    ]

    print(
        summary[columns].to_string(
            index=False
        )
    )

    print("\n=== STATUS POR CONDICAO E ALGORITMO ===")

    print(
        pd.crosstab(
            [
                summary["condition"],
                summary["algorithm"],
            ],
            summary["status"],
        ).to_string()
    )

    print("\n=== COMPARACAO R13 x R14 ===")

    columns = [
        "scenario_id",
        "algorithm",
        "status_R13",
        "status_R14",
        "total_changes_R13",
        "total_changes_R14",
        "time_changes_R13",
        "time_changes_R14",
        "sat_solve_calls_R13",
        "sat_solve_calls_R14",
        "runtime_seconds_R13",
        "runtime_seconds_R14",
        "monotonicity_check",
    ]

    print(
        comparison[columns].to_string(
            index=False
        )
    )

    print("\n=== AUDITORIA ===")

    print(
        audit["status"]
        .value_counts()
        .to_string()
    )

    divergences = audit[
        audit["status"] == "divergence"
    ]

    monotonicity_divergences = comparison[
        comparison["monotonicity_check"]
        == "divergence"
    ]

    if not divergences.empty:

        print("\nDivergencias internas:")

        print(
            divergences.to_string(
                index=False
            )
        )

    if not monotonicity_divergences.empty:

        print("\nDivergencias entre R13 e R14:")

        print(
            monotonicity_divergences.to_string(
                index=False
            )
        )

    print(
        f"\nResultados em: {OUTPUT_ROOT}"
    )


if __name__ == "__main__":
    main()
