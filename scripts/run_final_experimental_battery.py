
"""Bateria experimental definitiva R22 x R13.

200 blocos de cenarios e 1200 execucoes.
Reutiliza operadores e instrumentacao ja validados.

Executar a partir da raiz do repositorio:

    python scripts/run_final_experimental_battery.py --check-only
    python scripts/run_final_experimental_battery.py --stage pilot --output-dir results/reproduction_main
    python scripts/run_final_experimental_battery.py --stage full --output-dir results/reproduction_main
"""

import argparse
from collections import defaultdict
from hashlib import sha256
from importlib.metadata import version
import os
from pathlib import Path
import platform
import random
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

from timetable_revision.sat.pysat_oracle import PySATOracle

from timetable_revision.experiments import registry, persistence, metrics as experiment_metrics, validation
from timetable_revision.experiments.scenario_io import read_saved_scenarios


# ============================================================
# 1. Protocolo
# ============================================================

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"

OUTPUT = RESULTS / "final_experimental_battery"

INPUTS = {
    "R22": RESULTS / "final_battery_108_s50",
    "R13": (
        RESULTS
        / "room_reduction_13_scenarios"
        / "candidate_01"
    ),
}

CONFIG_R22 = (
    INPUTS["R22"] / "experiment_config.csv"
)

CONFIG_R13 = (
    INPUTS["R13"].parent / "generation_summary.csv"
)

ROOM_COUNTS = {
    "R22": 22,
    "R13": 13,
}

INPUT_FILES = registry.INPUT_FILES
VARIANTS = registry.VARIANTS
PAIRS = registry.PAIRS

GENERATION_SEED = 2026
ORDER_SEED = 2026112505

TIMEOUT_SECONDS = 300

PERTURBATION_TYPES = (
    "invalid_time",
    "invalid_room",
)

FINAL_STATUSES = {
    "solved",
    "timeout",
    "unrevisable",
    "error",
}

MEETING_KEYS = [
    "disciplina",
    "turma",
    "meeting_index",
]

PERTURBATION_COLUMNS = [
    "disruption_type",
    "disciplina",
    "turma",
    "dia",
    "inicio",
    "fim",
    "sala",
]


# ============================================================
# 2. Utilitarios
# ============================================================

def digest(path):

    return sha256(
        Path(path).read_bytes()
    ).hexdigest()


def read_raw(path):

    return pd.read_csv(
        path,
        sep=";",
        encoding="utf-8-sig",
        dtype=str,
        keep_default_na=False,
    )


def require(condition, message):

    if not condition:
        raise AssertionError(message)


def relative(path):

    return Path(path).resolve().relative_to(
        ROOT
    ).as_posix()


# ============================================================
# 3. Leitura das entradas
# ============================================================

def load_inputs(condition):

    folder = INPUTS[condition]

    for filename in INPUT_FILES:

        if not (folder / filename).is_file():
            raise FileNotFoundError(folder / filename)

    # Mesma convencao de leitura do Estudo IV.
    sigaa = persistence.read_csv(
        folder / "input_sigaa.csv"
    )

    preferences = persistence.read_csv(
        folder / "input_preferences.csv"
    )

    rooms = persistence.read_csv(
        folder / "input_rooms.csv"
    )

    allocations = persistence.read_csv(
        folder / "input_allocations.csv"
    )

    if (
        "docente_atual" not in allocations.columns
        and "docente" in allocations.columns
    ):

        allocations = allocations.rename(
            columns={"docente": "docente_atual"}
        )

    loaded = read_saved_scenarios(
        folder / "scenarios.csv"
    )

    scenarios = {
        scenario.scenario_id: scenario
        for scenario in loaded
    }

    require(
        len(loaded) == len(scenarios) == 100,
        f"{condition}: esperados 100 cenarios unicos.",
    )

    return (
        sigaa,
        preferences,
        rooms,
        allocations,
        scenarios,
    )


def validate_generation_configs():

    r22 = read_raw(CONFIG_R22)

    require(
        len(r22) == 1,
        "Configuracao R22 inesperada.",
    )

    r13 = read_raw(CONFIG_R13)

    r13 = r13[
        r13["candidate"] == "candidate_01"
    ]

    require(
        len(r13) == 1,
        "Configuracao candidate_01 ausente ou duplicada.",
    )

    for condition, row in [
        ("R22", r22.iloc[0]),
        ("R13", r13.iloc[0]),
    ]:

        require(
            int(row["seed"]) == GENERATION_SEED,
            f"{condition}: seed divergente.",
        )

        require(
            float(row["invalid_time_probability"]) == 0.21,
            f"{condition}: probabilidade InvalidTime.",
        )

        require(
            float(row["invalid_room_probability"]) == 0.25,
            f"{condition}: probabilidade InvalidRoom.",
        )

    require(
        int(r22.iloc[0]["scenario_count_per_type"]) == 50,
        "R22: quantidade de cenarios divergente.",
    )

    require(
        int(r13.iloc[0]["time_scenarios"]) == 50,
        "R13: quantidade InvalidTime divergente.",
    )

    require(
        int(r13.iloc[0]["room_scenarios"]) == 50,
        "R13: quantidade InvalidRoom divergente.",
    )

    require(
        int(r13.iloc[0]["rooms"]) == 13,
        "R13: quantidade de salas divergente.",
    )

    print("Configuracoes historicas de geracao: OK")


# ============================================================
# 4. Limite inferior da HD
# ============================================================

def affected_meetings(allocations, perturbation):

    section = allocations[
        (
            allocations["disciplina"]
            == perturbation.disciplina
        )
        & (
            allocations["turma"]
            == perturbation.turma
        )
    ]

    if perturbation.disruption_type == "invalid_room":

        affected = section[
            section["sala"] == perturbation.sala
        ]

        belief_type = "room"

    elif perturbation.disruption_type == "invalid_time":

        slot = (
            f"{perturbation.dia} "
            f"{perturbation.inicio}-{perturbation.fim}"
        )

        affected = section[
            section["horario"] == slot
        ]

        belief_type = "time"

    else:

        raise ValueError(
            perturbation.disruption_type
        )

    return affected, belief_type


def count_directly_invalidated(
    allocations,
    disruptions,
):

    invalidated = set()

    for perturbation in disruptions.itertuples(
        index=False
    ):

        affected, belief_type = affected_meetings(
            allocations,
            perturbation,
        )

        require(
            not affected.empty,
            (
                "Perturbacao sem correspondencia "
                f"na grade original: {perturbation}"
            ),
        )

        for row in affected.itertuples(index=False):

            invalidated.add((
                row.disciplina,
                row.turma,
                row.meeting_index,
                belief_type,
            ))

    return len(invalidated)


# ============================================================
# 5. Auditoria das entradas experimentais
# ============================================================

def validate_protocol():

    validate_generation_configs()

    metadata = []
    allocations_by_condition = {}
    rooms_by_condition = {}
    raw_scenarios = {}

    for condition in INPUTS:

        folder = INPUTS[condition]

        (
            sigaa,
            preferences,
            rooms,
            allocations,
            scenarios,
        ) = load_inputs(condition)

        expected_rooms = ROOM_COUNTS[condition]

        require(
            len(sigaa) == 108,
            f"{condition}: numero de turmas.",
        )

        require(
            len(allocations) == 210,
            f"{condition}: numero de encontros.",
        )

        require(
            len(rooms) == expected_rooms,
            f"{condition}: numero de salas.",
        )

        require(
            rooms["sala"].is_unique,
            f"{condition}: salas duplicadas.",
        )

        require(
            not allocations.duplicated(
                MEETING_KEYS
            ).any(),
            f"{condition}: encontros duplicados.",
        )

        require(
            _validate_room_inputs(
                allocations,
                rooms,
            ),
            f"{condition}: dominio de salas invalido.",
        )

        candidates = build_room_decision_candidates(
            allocations,
            rooms,
        )

        require(
            len(candidates) == 210 * expected_rooms,
            f"{condition}: numero de candidatos de sala.",
        )

        require(
            not candidates.duplicated(
                [*MEETING_KEYS, "sala"]
            ).any(),
            f"{condition}: candidatos duplicados.",
        )

        candidate_counts = candidates.groupby(
            MEETING_KEYS
        )["sala"].nunique()

        require(
            len(candidate_counts) == 210
            and candidate_counts.eq(
                expected_rooms
            ).all(),
            f"{condition}: dominio incompleto.",
        )

        raw_allocations = read_raw(
            folder / "input_allocations.csv"
        )

        raw = read_raw(
            folder / "scenarios.csv"
        )

        allocations_by_condition[condition] = (
            raw_allocations
        )

        rooms_by_condition[condition] = set(
            rooms["sala"]
        )

        raw_scenarios[condition] = raw

        require(
            set(raw["scenario_id"]) == set(scenarios),
            f"{condition}: cenarios divergentes.",
        )

        type_counts = defaultdict(int)

        for scenario_id, disruptions in raw.groupby(
            "scenario_id",
            sort=True,
        ):

            scenario = scenarios[scenario_id]

            require(
                disruptions["seed"].nunique() == 1,
                f"{scenario_id}: seeds inconsistentes.",
            )

            require(
                disruptions["disruption_type"].nunique() == 1,
                f"{scenario_id}: tipos inconsistentes.",
            )

            require(
                int(disruptions["seed"].iloc[0])
                == scenario.seed,
                f"{scenario_id}: seed divergente.",
            )

            require(
                disruptions["disruption_type"].iloc[0]
                == scenario.disruption_type,
                f"{scenario_id}: tipo divergente.",
            )

            count = len(scenario.perturbations)

            require(
                count == len(disruptions) and count > 0,
                f"{scenario_id}: perturbacoes divergentes.",
            )

            direct = count_directly_invalidated(
                raw_allocations,
                disruptions,
            )

            type_counts[
                scenario.disruption_type
            ] += 1

            metadata.append({
                "condition": condition,
                "room_count": expected_rooms,
                "scenario_id": scenario_id,
                "seed": int(scenario.seed),
                "perturbation_type": (
                    scenario.disruption_type
                ),
                "perturbation_count": count,
                "directly_invalidated_beliefs": direct,
            })

        require(
            dict(type_counts) == {
                "invalid_time": 50,
                "invalid_room": 50,
            },
            f"{condition}: distribuicao incorreta.",
        )

        print(
            f"{condition}: "
            f"turmas={len(sigaa)} | "
            f"encontros={len(allocations)} | "
            f"salas={expected_rooms} | "
            f"candidatos={len(candidates)} | "
            f"cenarios={len(scenarios)}"
        )

    # Identidade dos dados academicos.

    for filename in (
        "input_sigaa.csv",
        "input_preferences.csv",
    ):

        require(
            digest(INPUTS["R22"] / filename)
            == digest(INPUTS["R13"] / filename),
            f"Dados academicos divergentes: {filename}",
        )

    # R13 deve ser subconjunto do dominio R22.

    require(
        rooms_by_condition["R13"]
        < rooms_by_condition["R22"],
        "R13 nao e subconjunto proprio de R22.",
    )

    # A grade reduzida preserva todas as demais decisoes.

    a = (
        allocations_by_condition["R22"]
        .set_index(MEETING_KEYS)
        .sort_index()
    )

    b = (
        allocations_by_condition["R13"]
        .set_index(MEETING_KEYS)
        .sort_index()
    )

    require(
        a.index.equals(b.index),
        "Identidade dos encontros divergente.",
    )

    pd.testing.assert_frame_equal(
        a.drop(columns="sala"),
        b.drop(columns="sala"),
    )

    changed = a["sala"].ne(b["sala"])

    require(
        int(changed.sum()) == 36,
        "Esperadas 36 realocacoes de sala.",
    )

    sections = (
        a.loc[changed]
        .reset_index()[["disciplina", "turma"]]
        .drop_duplicates()
    )

    require(
        len(sections) == 19,
        "Esperadas 19 turmas realocadas.",
    )

    # Os identificadores, seeds e tipos devem coincidir.
    # As perturbacoes InvalidRoom nao precisam coincidir.

    meta = pd.DataFrame(metadata)

    left = meta[
        meta["condition"] == "R22"
    ].set_index("scenario_id").sort_index()

    right = meta[
        meta["condition"] == "R13"
    ].set_index("scenario_id").sort_index()

    require(
        left.index.equals(right.index),
        "Identificadores R22/R13 divergentes.",
    )

    for column in ("seed", "perturbation_type"):

        require(
            left[column].eq(right[column]).all(),
            f"Metadados R22/R13 divergentes: {column}",
        )

    same_time = 0
    same_room = 0

    for scenario_id in left.index:

        values = []

        for condition in ("R22", "R13"):

            df = raw_scenarios[condition]

            current = df.loc[
                df["scenario_id"] == scenario_id,
                PERTURBATION_COLUMNS,
            ]

            values.append(
                current.sort_values(
                    PERTURBATION_COLUMNS
                ).reset_index(drop=True)
            )

        equal = values[0].equals(values[1])

        if (
            left.loc[scenario_id, "perturbation_type"]
            == "invalid_time"
        ):

            require(
                equal,
                f"InvalidTime divergente: {scenario_id}",
            )

            same_time += 1

        else:

            same_room += int(equal)

    print(
        "InvalidTime identicos:",
        f"{same_time}/50",
    )

    print(
        "InvalidRoom identicos:",
        f"{same_room}/50",
    )

    print("Realocacoes de sala: 36")
    print("Turmas realocadas: 19")
    print("Demais alocacoes preservadas: OK")

    print("\nEntradas experimentais: OK")

    return metadata


# ============================================================
# 6. Ordem randomizada e selecao piloto
# ============================================================

def build_execution_plan(metadata):

    rng = random.Random(ORDER_SEED)

    pilot = []
    remaining = []

    # Seleciona um bloco de cada estrato:
    # R22/InvalidTime, R22/InvalidRoom,
    # R13/InvalidTime, R13/InvalidRoom.

    for condition in INPUTS:

        for disruption in PERTURBATION_TYPES:

            group = sorted(
                (
                    row.copy()
                    for row in metadata
                    if row["condition"] == condition
                    and row["perturbation_type"] == disruption
                ),
                key=lambda row: row["scenario_id"],
            )

            require(
                len(group) == 50,
                "Estrato experimental incompleto.",
            )

            rng.shuffle(group)

            pilot.append(group[0])
            remaining.extend(group[1:])

    rng.shuffle(pilot)
    rng.shuffle(remaining)

    plan = []
    block_index = 0

    for stage, blocks in (
        ("pilot", pilot),
        ("full", remaining),
    ):

        for block in blocks:

            block_index += 1

            algorithms = list(VARIANTS)
            rng.shuffle(algorithms)

            for position, algorithm in enumerate(
                algorithms,
                start=1,
            ):

                family, objective, _ = VARIANTS[
                    algorithm
                ]

                plan.append({
                    **block,
                    "stage": stage,
                    "block_index": block_index,
                    "position_in_block": position,
                    "execution_index": len(plan) + 1,
                    "algorithm": algorithm,
                    "family": family,
                    "objective": objective,
                })

    require(
        len(plan) == 1200,
        "Esperadas 1200 execucoes.",
    )

    require(
        len({
            (
                row["condition"],
                row["scenario_id"],
                row["algorithm"],
            )
            for row in plan
        }) == 1200,
        "Execucoes duplicadas no plano.",
    )

    require(
        sum(
            row["stage"] == "pilot"
            for row in plan
        ) == 24,
        "Esperadas 24 execucoes piloto.",
    )

    return plan


# ============================================================
# 7. Manifesto experimental
# ============================================================

def build_manifest(metadata, plan):

    source_root = (
        Path(registry.__file__)
        .resolve()
        .parents[1]
    )

    input_hashes = {}

    for folder in INPUTS.values():

        for filename in INPUT_FILES:

            path = folder / filename

            input_hashes[relative(path)] = digest(path)

    for path in (CONFIG_R22, CONFIG_R13):

        input_hashes[relative(path)] = digest(path)

    source_hashes = {
        path.relative_to(
            source_root
        ).as_posix(): digest(path)
        for path in sorted(
            source_root.rglob("*.py")
        )
    }

    return {
        "study": "final_experimental_battery",
        "conditions": ROOM_COUNTS,
        "generation_seed": GENERATION_SEED,
        "execution_order_seed": ORDER_SEED,
        "invalid_time_probability": 0.21,
        "invalid_room_probability": 0.25,
        "original_sections": 108,
        "original_meetings": 210,
        "original_beliefs": 528,
        "scenario_count_per_type": 50,
        "planned_runs": 1200,
        "pilot_runs": 24,
        "timeout_seconds": TIMEOUT_SECONDS,
        "timeout_scope": "subprocess_wall_clock",
        "max_shift_minutes": None,
        "execution_mode": "sequential",
        "worker_pythonhashseed": "0",
        "objectives": {
            "A": ["min_hamming_distance"],
            "B": [
                "min_hamming_distance",
                "min_time_changes",
            ],
        },
        "python_version": sys.version,
        "python_executable": sys.executable,
        "python_sat_version": version("python-sat"),
        "pandas_version": pd.__version__,
        "numpy_version": version("numpy"),
        "platform": platform.platform(),
        "runner_sha256": digest(Path(__file__)),
        "inputs_sha256": input_hashes,
        "source_sha256": source_hashes,
        "scenario_metadata": metadata,
        "execution_plan": plan,
    }


def initialize_output(manifest):

    path = OUTPUT / "manifest.json"

    if path.is_file():

        previous = persistence.load_json(path)

        require(
            previous == manifest,
            (
                "Manifesto divergente. Retomada bloqueada: "
                "codigo, entradas, ambiente ou protocolo "
                "foram modificados."
            ),
        )

    else:

        if OUTPUT.exists() and any(
            OUTPUT.iterdir()
        ):

            raise RuntimeError(
                "Diretorio de saida sem manifesto valido."
            )

        persistence.atomic_json(path, manifest)

    persistence.atomic_csv(
        OUTPUT / "execution_plan.csv",
        pd.DataFrame(manifest["execution_plan"]),
    )

    persistence.atomic_csv(
        OUTPUT / "scenario_metadata.csv",
        pd.DataFrame(manifest["scenario_metadata"]),
    )


# ============================================================
# 8. Validacao adicional das solucoes
# ============================================================

def validate_perturbations(
    revised_allocations,
    disruptions,
):

    revised = revised_allocations.copy()

    for column in ("disciplina", "turma"):

        revised[column] = revised[column].astype(str)

    require(
        not revised.duplicated(
            MEETING_KEYS
        ).any(),
        "Encontros duplicados na solucao.",
    )

    for perturbation in disruptions.itertuples(
        index=False
    ):

        affected, _ = affected_meetings(
            revised,
            perturbation,
        )

        require(
            affected.empty,
            (
                "Perturbacao nao satisfeita: "
                f"{perturbation}"
            ),
        )


# ============================================================
# 9. Worker independente
# ============================================================

def worker(
    condition,
    scenario_id,
    algorithm,
    attempt_dir,
):

    (
        sigaa,
        preferences,
        rooms,
        allocations,
        scenarios,
    ) = load_inputs(condition)

    scenario = scenarios[scenario_id]

    family, objective, revision = VARIANTS[
        algorithm
    ]

    raw_allocations = read_raw(
        INPUTS[condition] / "input_allocations.csv"
    )

    raw = read_raw(
        INPUTS[condition] / "scenarios.csv"
    )

    disruptions = raw[
        raw["scenario_id"] == scenario_id
    ]

    direct = count_directly_invalidated(
        raw_allocations,
        disruptions,
    )

    payload = {
        **experiment_metrics.empty_metrics(),
        "additional_changes": None,
        "lower_bound_reached": None,
        "status": "error",
        "error_message": None,
    }

    PySATOracle.reset_global_metrics()

    runtime = None
    start = perf_counter()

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

        validate_perturbations(
            result.revised_allocations,
            disruptions,
        )

        original_keys = (
            allocations[MEETING_KEYS]
            .astype(str)
            .sort_values(MEETING_KEYS)
            .reset_index(drop=True)
        )

        revised_keys = (
            result.revised_allocations[MEETING_KEYS]
            .astype(str)
            .sort_values(MEETING_KEYS)
            .reset_index(drop=True)
        )

        pd.testing.assert_frame_equal(
            original_keys,
            revised_keys,
        )

        hd = metrics["total_changes"]

        require(
            hd >= direct,
            "HD abaixo do limite inferior.",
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

        payload.update({
            "runtime_seconds": runtime,
            "additional_changes": hd - direct,
            "lower_bound_reached": hd == direct,
            "status": "solved",
        })

    except Exception as error:

        if runtime is None:
            runtime = perf_counter() - start

        payload.update(
            experiment_metrics.collect_metrics(
                family,
                runtime,
            )
        )

        status = (
            "unrevisable"
            if isinstance(
                error,
                UnrevisableBeliefBaseError,
            )
            else "error"
        )

        payload.update({
            "runtime_seconds": runtime,
            "status": status,
            "error_message": (
                f"{type(error).__name__}: {error}"
            ),
        })

        traceback.print_exc()

    persistence.atomic_json(
        attempt_dir / "worker_result.json",
        payload,
    )


# ============================================================
# 10. Execucao com timeout e persistencia
# ============================================================

def result_path(job):

    return (
        OUTPUT
        / job["condition"]
        / job["scenario_id"]
        / job["algorithm"]
        / "result.json"
    )


def load_saved_result(job):

    path = result_path(job)

    if not path.is_file():
        return None

    row = persistence.load_json(path)

    for key, value in job.items():

        require(
            row.get(key) == value,
            f"Resultado divergente do plano: {path}",
        )

    require(
        row["status"] in FINAL_STATUSES,
        f"Status invalido: {path}",
    )

    return row


def execute_job(job):

    previous = load_saved_result(job)

    if previous is not None:
        return previous

    destination = result_path(job)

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

    row = {
        **job,
        **experiment_metrics.empty_metrics(),
        "max_shift_minutes": None,
        "timeout_seconds": TIMEOUT_SECONDS,
        "additional_changes": None,
        "lower_bound_reached": None,
        "status": "error",
        "error_message": None,
        "wall_seconds": None,
        "attempt_directory": (
            attempt_dir.relative_to(
                OUTPUT.resolve()
            ).as_posix()
        ),
    }

    command = [
        sys.executable,
        "-u",
        str(Path(__file__).resolve()),
        "--worker",
        job["condition"],
        job["scenario_id"],
        job["algorithm"],
        str(attempt_dir),
    ]

    environment = os.environ.copy()
    environment["PYTHONHASHSEED"] = "0"

    print(
        f"\n[{job['execution_index']}/1200] "
        f"{job['condition']} | "
        f"{job['scenario_id']} | "
        f"{job['algorithm']}",
        flush=True,
    )

    start = perf_counter()

    try:

        with (
            attempt_dir / "execution.log"
        ).open("wb") as log:

            completed = subprocess.run(
                command,
                cwd=ROOT,
                env=environment,
                stdout=log,
                stderr=subprocess.STDOUT,
                timeout=TIMEOUT_SECONDS,
                check=False,
            )

        payload_path = (
            attempt_dir / "worker_result.json"
        )

        if (
            completed.returncode == 0
            and payload_path.is_file()
        ):

            payload = persistence.load_json(payload_path)

            require(
                payload["status"] in {
                    "solved",
                    "unrevisable",
                    "error",
                },
                "Status invalido do worker.",
            )

            row.update(payload)

        else:

            row["error_message"] = (
                "Worker nao concluiu corretamente. "
                f"Return code: {completed.returncode}. "
                "Consulte execution.log."
            )

    except subprocess.TimeoutExpired:

        row.update({
            "status": "timeout",
            "error_message": (
                f"Limite de {TIMEOUT_SECONDS}s excedido."
            ),
        })

    except Exception as error:

        row.update({
            "status": "error",
            "error_message": (
                f"{type(error).__name__}: {error}"
            ),
        })

    row["wall_seconds"] = perf_counter() - start

    persistence.atomic_json(
        destination,
        row,
    )

    print(
        f"  status={row['status']} | "
        f"HD={row['total_changes']} | "
        f"T={row['time_changes']} | "
        f"D0={row['directly_invalidated_beliefs']} | "
        f"adicionais={row['additional_changes']} | "
        f"wall={row['wall_seconds']:.3f}s",
        flush=True,
    )

    return row


# ============================================================
# 11. Auditoria entre operadores
# ============================================================

def is_solved(row):

    return (
        row is not None
        and row["status"] == "solved"
    )


def build_audit(rows):

    blocks = defaultdict(list)

    for row in rows:

        key = (
            row["condition"],
            row["scenario_id"],
        )

        blocks[key].append(row)

    audit = []

    for (
        condition,
        scenario_id,
    ), current in blocks.items():

        base = {
            "condition": condition,
            "scenario_id": scenario_id,
            "perturbation_type": (
                current[0]["perturbation_type"]
            ),
            "stage": current[0]["stage"],
            "recorded_runs": len(current),
        }

        indexed = {
            row["algorithm"]: row
            for row in current
        }

        require(
            len(indexed) == len(current),
            "Resultados duplicados no bloco.",
        )

        solved = [
            row
            for row in current
            if is_solved(row)
        ]

        lex = [
            row
            for row in solved
            if row["objective"] == "B"
        ]

        feasibility = [
            row["status"]
            for row in current
            if row["status"] in {
                "solved",
                "unrevisable",
            }
        ]

        checks = [
            (
                "common_primary_optimum",
                [
                    row["total_changes"]
                    for row in solved
                ],
                6,
            ),
            (
                "common_lex_optimum",
                [
                    (
                        row["total_changes"],
                        row["time_changes"],
                    )
                    for row in lex
                ],
                3,
            ),
            (
                "feasibility_consistency",
                feasibility,
                6,
            ),
        ]

        for name, values, expected in checks:

            if len(values) < 2:

                status = "not_comparable"

            elif len(set(values)) > 1:

                status = "divergence"

            else:

                status = "ok"

            audit.append({
                **base,
                "check": name,
                "status": status,
                "compared_runs": len(values),
                "expected_runs": expected,
                "complete_comparison": (
                    len(values) == expected
                ),
                "details": str(sorted(set(values))),
            })

        # Comparacao A x B por familia.

        for family, a_name, b_name in PAIRS:

            a = indexed.get(a_name)
            b = indexed.get(b_name)

            comparable = (
                is_solved(a) and is_solved(b)
            )

            gain = None
            runtime_delta = None

            if comparable:

                valid = (
                    a["total_changes"]
                    == b["total_changes"]
                    and b["time_changes"]
                    <= a["time_changes"]
                )

                status = (
                    "ok" if valid else "divergence"
                )

                gain = (
                    a["time_changes"]
                    - b["time_changes"]
                )

                runtime_delta = (
                    b["runtime_seconds"]
                    - a["runtime_seconds"]
                )

            else:

                status = "not_comparable"

            audit.append({
                **base,
                "check": f"paired_A_B_{family}",
                "status": status,
                "compared_runs": (
                    int(is_solved(a))
                    + int(is_solved(b))
                ),
                "expected_runs": 2,
                "complete_comparison": comparable,
                "time_changes_avoided": gain,
                "runtime_delta_B_minus_A": runtime_delta,
                "details": (
                    f"A={a['status'] if a else 'pending'}, "
                    f"B={b['status'] if b else 'pending'}"
                ),
            })

    return pd.DataFrame(audit)


# ============================================================
# 12. Consolidacao incremental
# ============================================================

def collect_saved_rows(plan):

    rows = []

    for job in plan:

        row = load_saved_result(job)

        if row is not None:
            rows.append(row)

    return rows


def refresh_summaries(rows):

    if not rows:
        return

    summary = pd.DataFrame(rows)

    summary = summary.sort_values(
        "execution_index"
    ).reset_index(drop=True)

    audit = build_audit(rows)

    persistence.atomic_csv(
        OUTPUT / "summary.csv",
        summary,
    )

    persistence.atomic_csv(
        OUTPUT / "audit.csv",
        audit,
    )


def check_for_blockers(rows):

    errors = [
        row
        for row in rows
        if row["status"] == "error"
    ]

    if errors:

        first = errors[0]

        raise RuntimeError(
            "Erro de execucao preservado. "
            "Investigue antes de continuar: "
            f"{OUTPUT / first['attempt_directory']}"
        )

    audit = build_audit(rows)

    if not audit.empty:

        divergences = audit[
            audit["status"] == "divergence"
        ]

        if not divergences.empty:

            print(
                divergences.to_string(index=False)
            )

            raise RuntimeError(
                "Divergencia entre operadores. "
                "Resultados preservados para investigacao."
            )


def print_progress(rows):

    print(
        f"\nExecucoes registradas: {len(rows)}/1200"
    )

    if not rows:
        return

    summary = pd.DataFrame(rows)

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

    audit = build_audit(rows)

    print("\n=== AUDITORIA ===")

    print(
        audit["status"]
        .value_counts()
        .to_string()
    )

    solved = summary[
        summary["status"] == "solved"
    ]

    if not solved.empty:

        print("\n=== TEMPOS DAS EXECUCOES RESOLVIDAS ===")

        print(
            solved.groupby([
                "condition",
                "algorithm",
            ])["runtime_seconds"]
            .agg(["count", "mean", "median"])
            .round(4)
            .to_string()
        )


# ============================================================
# 13. Interface principal
# ============================================================

def main():

    global OUTPUT

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--check-only",
        action="store_true",
    )

    parser.add_argument(
        "--stage",
        choices=("pilot", "full"),
        default="pilot",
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

        condition, scenario_id, algorithm, attempt = (
            args.worker
        )

        worker(
            condition,
            scenario_id,
            algorithm,
            Path(attempt),
        )

        return


    if args.output_dir is None:

        if not args.check_only:
            parser.error(
                "--output-dir e obrigatorio "
                "para executar os experimentos."
            )

    else:

        historical = OUTPUT.resolve()
        requested = args.output_dir.resolve()

        if (
            requested == historical
            or historical in requested.parents
        ):

            parser.error(
                "A pasta historica esta protegida. "
                "Escolha outra pasta de saida."
            )

        OUTPUT = requested

    print("=== PROTOCOLO EXPERIMENTAL ===")

    metadata = validate_protocol()

    plan = build_execution_plan(metadata)

    manifest = build_manifest(
        metadata,
        plan,
    )

    print("\n=== PLANO DE EXECUCAO ===")

    print("Blocos:", 200)
    print("Execucoes:", len(plan))
    print("Etapa piloto: 24")
    print("Etapa restante: 1176")
    print("Seed de ordenacao:", ORDER_SEED)
    print("Timeout:", TIMEOUT_SECONDS)

    plan_df = pd.DataFrame(plan)

    print("\n=== BLOCOS DA ETAPA PILOTO ===")

    print(
        plan_df[
            plan_df["stage"] == "pilot"
        ][[
            "block_index",
            "condition",
            "scenario_id",
            "perturbation_type",
            "perturbation_count",
            "directly_invalidated_beliefs",
        ]]
        .drop_duplicates()
        .to_string(index=False)
    )

    print("\n=== PRIMEIRAS 24 EXECUCOES ===")

    print(
        plan_df.head(24)[[
            "execution_index",
            "condition",
            "scenario_id",
            "algorithm",
        ]].to_string(index=False)
    )

    if args.check_only:

        print("\nValidacao do protocolo: OK")
        print("Nenhum operador foi executado.")
        print("Nenhum resultado foi gerado.")

        return

    initialize_output(manifest)

    rows = collect_saved_rows(plan)

    refresh_summaries(rows)
    check_for_blockers(rows)

    recorded = {
        row["execution_index"]
        for row in rows
    }

    if args.stage == "full":

        missing_pilot = [
            job
            for job in plan
            if job["stage"] == "pilot"
            and job["execution_index"] not in recorded
        ]

        require(
            not missing_pilot,
            "Conclua a etapa piloto primeiro.",
        )

    selected = [
        job
        for job in plan
        if job["stage"] == args.stage
        and job["execution_index"] not in recorded
    ]

    print(
        f"\nEtapa: {args.stage} | "
        f"Pendentes: {len(selected)}"
    )

    try:

        for job in selected:

            row = execute_job(job)
            rows.append(row)

            # O JSON individual ja foi persistido.
            # Atualiza os CSVs ao concluir cada bloco,
            # ou imediatamente em caso de erro.

            if (
                job["position_in_block"] == 6
                or row["status"] == "error"
            ):

                refresh_summaries(rows)
                check_for_blockers(rows)

                print(
                    f"Progresso acumulado: "
                    f"{len(rows)}/1200",
                    flush=True,
                )

    finally:

        # Reconstrucao a partir dos JSONs persistidos,
        # inclusive em caso de interrupcao.

        rows = collect_saved_rows(plan)

        refresh_summaries(rows)

    # Verifica que entradas e codigo permaneceram fixos.

    require(
        build_manifest(metadata, plan) == manifest,
        "O protocolo ou ambiente mudou durante a execucao.",
    )

    check_for_blockers(rows)

    print_progress(rows)

    print(f"\nEtapa {args.stage} concluida.")
    print("Resultados em:", OUTPUT)


if __name__ == "__main__":
    main()
