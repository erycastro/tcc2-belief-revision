
"""Consolidacao reproduzivel dos quatro estudos do TCC2.

Le os resultados experimentais existentes.
Nao executa operadores e nao modifica as fontes.

Uso:
    python scripts/analyze_final_results.py --check-only
    python scripts/analyze_final_results.py --output-dir results/final_analysis_v2
"""

import argparse
import json
import platform
import subprocess

from hashlib import sha256
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# ============================================================
# 1. Configuracao
# ============================================================

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
OUTPUT = RESULTS / "final_analysis_v2"

TABLES = OUTPUT / "tables"
FIGURES = OUTPUT / "figures"

BASELINE = [
    "kernel-reiter",
    "partial-meet-reiter",
    "maxsat-rc2",
]

ALGORITHMS = [
    "kernel-reiter",
    "kernel-reiter-lex",
    "partial-meet-reiter",
    "partial-meet-reiter-lex",
    "maxsat-rc2",
    "maxsat-rc2-lex",
]

REITER = [
    algorithm
    for algorithm in ALGORITHMS
    if not algorithm.startswith("maxsat")
]

LABELS = {
    "kernel-reiter": "Kernel",
    "kernel-reiter-lex": "Kernel Lex",
    "partial-meet-reiter": "Partial Meet",
    "partial-meet-reiter-lex": "Partial Meet Lex",
    "maxsat-rc2": "MaxSAT",
    "maxsat-rc2-lex": "MaxSAT Lex",
}

COLORS = {
    "kernel": "#35679A",
    "partial-meet": "#C07A35",
    "maxsat": "#54836A",
    "R13": "#35679A",
    "R14": "#82AD96",
    "oracle": "#35679A",
    "non_oracle": "#A8AFB7",
}

TYPES = {
    "invalid_time": "InvalidTime",
    "invalid_room": "InvalidRoom",
}

FAMILIES = [
    "kernel",
    "partial-meet",
    "maxsat",
]

FAMILY_LABELS = {
    "kernel": "Kernel",
    "partial-meet": "Partial Meet",
    "maxsat": "MaxSAT",
}

SOURCES = {
    "main": "final_experimental_battery/summary.csv",
    "main_audit": "final_experimental_battery/audit.csv",
    "metadata": "final_experimental_battery/scenario_metadata.csv",
    "plan": "final_experimental_battery/execution_plan.csv",
    "study3": "peak_six_operator_comparison/summary.csv",
    "peak_comparison": "peak_six_operator_comparison/comparison_A_vs_B.csv",
    "remainders": "peak_partial_meet_remainder_analysis/remainder_quality.csv",
    "removed": "peak_partial_meet_remainder_analysis/remainder_removed_beliefs.csv",
    "last_tie": "peak_partial_meet_last_tie/summary.csv",
    "study4": "room_availability_controlled_result/summary.csv",
    "study4_audit": "room_availability_controlled_result/audit.csv",
    "study4_comparison": "room_availability_controlled_result/comparison_R13_R14.csv",
    "study4_selection": "room_availability_controlled_result/selection.csv",
    "constraints": "final_battery_108_s50/constraint_breakdown.csv",
    "eligibility": "final_battery_108_s50/section_eligibility.csv",
    "preparation": "final_battery_108_s50/preparation_summary.csv",
    "config": "final_battery_108_s50/experiment_config.csv",
    "scenario_statistics": "final_battery_108_s50/scenario_statistics.csv",
    "candidates": "room_reduction_13_candidates/candidate_summary.csv",
    "reassignments": "room_reduction_13_candidates/candidate_01/room_reassignments.csv",
    "generation": "room_reduction_13_scenarios/generation_summary.csv",
    "R22_allocations": "final_battery_108_s50/input_allocations.csv",
    "R22_rooms": "final_battery_108_s50/input_rooms.csv",
    "R22_scenarios": "final_battery_108_s50/scenarios.csv",
    "R13_allocations": "room_reduction_13_scenarios/candidate_01/input_allocations.csv",
    "R13_rooms": "room_reduction_13_scenarios/candidate_01/input_rooms.csv",
    "R13_scenarios": "room_reduction_13_scenarios/candidate_01/scenarios.csv",
    "peak_allocations": "room_reduction_13_peak_single_input/input_allocations.csv",
    "peak_rooms": "room_reduction_13_peak_single_input/input_rooms.csv",
    "peak_scenarios": "room_reduction_13_peak_single_input/scenarios.csv",
    "controlled_R13_allocations": "room_availability_controlled_input/R13/input_allocations.csv",
    "controlled_R13_rooms": "room_availability_controlled_input/R13/input_rooms.csv",
    "controlled_R13_scenarios": "room_availability_controlled_input/R13/scenarios.csv",
    "controlled_R14_allocations": "room_availability_controlled_input/R14/input_allocations.csv",
    "controlled_R14_rooms": "room_availability_controlled_input/R14/input_rooms.csv",
    "controlled_R14_scenarios": "room_availability_controlled_input/R14/scenarios.csv",
}

TEXT_INPUTS = {
    name
    for name in SOURCES
    if name.endswith(
        ("_allocations", "_rooms", "_scenarios")
    )
}

SAT_METRICS = [
    "sat_solver_builds",
    "sat_solver_reuses",
    "sat_solve_calls",
    "sat_sat_results",
    "sat_unsat_results",
    "sat_core_extractions",
    "sat_core_literals_total",
    "sat_max_core_size",
    "sat_assumptions_total",
    "sat_max_assumptions",
    "cnf_clauses",
    "cnf_variables",
    "sat_solver_bootstrap_seconds",
    "sat_solve_seconds",
    "sat_mean_solve_seconds",
    "sat_oracle_seconds",
    "non_oracle_seconds",
]

TIME_METRICS = [
    "runtime_seconds",
    "sat_solver_bootstrap_seconds",
    "sat_solve_seconds",
    "sat_oracle_seconds",
    "non_oracle_seconds",
]


# ============================================================
# 2. Leitura e persistencia
# ============================================================


def read_sources():

    data = {}

    for name, relative_path in SOURCES.items():

        path = RESULTS / relative_path

        if not path.is_file():
            raise FileNotFoundError(path)

        kwargs = {}

        if name in TEXT_INPUTS:
            kwargs = {
                "dtype": str,
                "keep_default_na": False,
            }

        data[name] = pd.read_csv(
            path,
            sep=";",
            encoding="utf-8-sig",
            **kwargs,
        )

        print(
            f"{name}: "
            f"{data[name].shape[0]} linhas | "
            f"{data[name].shape[1]} colunas"
        )

    return data


def digest(path):

    return sha256(
        path.read_bytes()
    ).hexdigest()


def write_table(name, df):

    path = TABLES / f"{name}.csv"

    df.to_csv(
        path,
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    print("Tabela:", path.name)


def save_figure(name, fig):

    fig.tight_layout()

    fig.savefig(
        FIGURES / f"{name}.pdf",
        bbox_inches="tight",
    )

    fig.savefig(
        FIGURES / f"{name}.png",
        dpi=300,
        bbox_inches="tight",
    )

    plt.close(fig)

    print("Figura:", name)


# ============================================================
# 3. Funcoes auxiliares de analise
# ============================================================


def family_of(algorithm):

    if algorithm.startswith("kernel"):
        return "kernel"

    if algorithm.startswith("partial-meet"):
        return "partial-meet"

    if algorithm.startswith("maxsat"):
        return "maxsat"

    raise ValueError(algorithm)


def runtime_statistics(df, groups):

    return (
        df.groupby(groups)["runtime_seconds"]
        .agg([
            "count",
            "mean",
            "median",
            "std",
            "min",
            "max",
        ])
        .reset_index()
    )


def verify_runs(
    df,
    expected_scenarios,
    algorithms,
    conditions=None,
):

    keys = ["scenario_id", "algorithm"]

    if conditions is not None:
        keys.insert(0, "condition")

    expected_rows = (
        expected_scenarios * len(algorithms)
    )

    if conditions is not None:
        expected_rows *= len(conditions)

    assert len(df) == expected_rows
    assert not df.duplicated(keys).any()
    assert df["status"].eq("solved").all()

    assert set(df["algorithm"]) == set(algorithms)

    assert (
        df["scenario_id"].nunique()
        == expected_scenarios
    )

    if conditions is not None:
        assert set(df["condition"]) == set(conditions)

    assert df["runtime_seconds"].notna().all()
    assert df["runtime_seconds"].gt(0).all()

    components = (
        df["professor_changes"]
        + df["time_changes"]
        + df["room_changes"]
    )

    assert components.eq(
        df["total_changes"]
    ).all()

    groups = ["scenario_id"]

    if conditions is not None:
        groups.insert(0, "condition")

    sizes = df.groupby(groups).size()

    assert sizes.eq(len(algorithms)).all()

    assert (
        df.groupby(groups)["total_changes"]
        .nunique()
        .eq(1)
        .all()
    )


def direct_invalidation_table(
    summary,
    scenarios,
    allocations,
):

    rows = []

    keys = [
        "disciplina",
        "turma",
        "meeting_index",
    ]

    assert not allocations.duplicated(keys).any()

    for scenario_id, current in summary.groupby(
        "scenario_id"
    ):

        disruptions = scenarios[
            scenarios["scenario_id"] == scenario_id
        ]

        invalidated = set()

        for row in disruptions.itertuples(
            index=False
        ):

            section = allocations[
                (allocations["disciplina"] == row.disciplina)
                & (allocations["turma"] == row.turma)
            ]

            if row.disruption_type == "invalid_room":

                affected = section[
                    section["sala"] == row.sala
                ]

                belief_type = "room"

            elif row.disruption_type == "invalid_time":

                time = (
                    f"{row.dia} "
                    f"{row.inicio}-{row.fim}"
                )

                affected = section[
                    section["horario"] == time
                ]

                belief_type = "time"

            else:
                raise ValueError(
                    row.disruption_type
                )

            if affected.empty:
                raise AssertionError(
                    f"Perturbacao sem correspondencia: {row}"
                )

            for meeting in affected.itertuples(
                index=False
            ):

                invalidated.add((
                    meeting.disciplina,
                    meeting.turma,
                    meeting.meeting_index,
                    belief_type,
                ))

        assert current[
            "perturbation_count"
        ].eq(len(disruptions)).all()

        assert current[
            "total_changes"
        ].nunique() == 1

        hd = int(
            current["total_changes"].iloc[0]
        )

        lower_bound = len(invalidated)

        assert hd >= lower_bound

        rows.append({
            "scenario_id": scenario_id,
            "perturbation_type": (
                current["perturbation_type"].iloc[0]
            ),
            "perturbation_count": len(disruptions),
            "directly_invalidated_beliefs": lower_bound,
            "total_changes": hd,
            "additional_changes": hd - lower_bound,
            "lower_bound_reached": hd == lower_bound,
        })

    return pd.DataFrame(rows)


def paired_objectives(df):

    pairs = {
        "kernel": (
            "kernel-reiter",
            "kernel-reiter-lex",
        ),
        "partial-meet": (
            "partial-meet-reiter",
            "partial-meet-reiter-lex",
        ),
        "maxsat": (
            "maxsat-rc2",
            "maxsat-rc2-lex",
        ),
    }

    expected_algorithms = {
        algorithm
        for pair in pairs.values()
        for algorithm in pair
    }

    assert set(df["algorithm"]) == expected_algorithms

    print("\nRotulos originais das configuracoes:")

    print(
        df[[
            "algorithm",
            "family",
            "objective",
        ]]
        .drop_duplicates()
        .sort_values("algorithm")
        .to_string(index=False)
    )

    groups = ["scenario_id"]

    if "condition" in df.columns:
        groups.insert(0, "condition")

    rows = []

    for key, current in df.groupby(groups):

        if not isinstance(key, tuple):
            key = (key,)

        metadata = dict(
            zip(groups, key, strict=True)
        )

        assert len(current) == 6, metadata

        assert current["algorithm"].is_unique, metadata

        assert set(
            current["algorithm"]
        ) == expected_algorithms, metadata

        for family, (
            algorithm_a,
            algorithm_b,
        ) in pairs.items():

            a = current[
                current["algorithm"] == algorithm_a
            ]

            b = current[
                current["algorithm"] == algorithm_b
            ]

            assert len(a) == 1, (
                metadata,
                algorithm_a,
            )

            assert len(b) == 1, (
                metadata,
                algorithm_b,
            )

            a = a.iloc[0]
            b = b.iloc[0]

            assert a["status"] == "solved"
            assert b["status"] == "solved"

            assert a["total_changes"] == b["total_changes"], (
                metadata,
                family,
                "Divergencia no objetivo primario",
            )

            assert b["time_changes"] <= a["time_changes"], (
                metadata,
                family,
                "Deterioracao do objetivo secundario",
            )

            rows.append({
                **metadata,
                "family": family,
                "hd_A": a["total_changes"],
                "hd_B": b["total_changes"],
                "time_changes_A": a["time_changes"],
                "time_changes_B": b["time_changes"],
                "time_changes_avoided": (
                    a["time_changes"]
                    - b["time_changes"]
                ),
                "runtime_seconds_A": (
                    a["runtime_seconds"]
                ),
                "runtime_seconds_B": (
                    b["runtime_seconds"]
                ),
                "runtime_delta_B_minus_A": (
                    b["runtime_seconds"]
                    - a["runtime_seconds"]
                ),
            })

    result = pd.DataFrame(rows)

    expected_pairs = (
        df[groups].drop_duplicates().shape[0]
        * len(pairs)
    )

    assert len(result) == expected_pairs

    assert not result.duplicated(
        [*groups, "family"]
    ).any()

    print(
        f"Comparacoes pareadas validadas: "
        f"{len(result)}"
    )

    return result


def minutes(value):

    hour, minute = value.split(":")

    return int(hour) * 60 + int(minute)


def parse_time(value):

    day, interval = value.strip().split()
    start, end = interval.split("-")

    return (
        day,
        minutes(start),
        minutes(end),
    )


def room_availability(allocations, rooms):

    df = allocations.copy()

    domain = set(rooms["sala"])

    assert len(domain) in (13, 14, 22)
    assert len(df) == 210

    assert set(df["sala"]) <= domain

    parsed = df["horario"].apply(parse_time)

    df[["day", "start", "end"]] = pd.DataFrame(
        parsed.tolist(),
        index=df.index,
    )

    assert df["start"].lt(df["end"]).all()

    counts = []

    for index, meeting in df.iterrows():

        overlapping = df[
            (df["day"] == meeting["day"])
            & (df["start"] < meeting["end"])
            & (df["end"] > meeting["start"])
            & (df.index != index)
        ]

        occupied = set(overlapping["sala"])

        assert meeting["sala"] not in occupied

        alternatives = (
            domain - occupied - {meeting["sala"]}
        )

        counts.append(len(alternatives))

    distribution = (
        pd.Series(
            counts,
            name="free_alternatives",
        )
        .value_counts()
        .sort_index()
        .rename("meeting_count")
        .reset_index()
    )

    assert distribution["meeting_count"].sum() == 210

    return distribution


def git_output(*args):

    try:

        result = subprocess.run(
            ["git", *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        )

        return result.stdout.strip()

    except (
        OSError,
        subprocess.CalledProcessError,
    ):

        return None


# ============================================================
# 4. Validacao das fontes e dos manifestos historicos
# ============================================================

HISTORICAL_MANIFESTS = {
    "main": "final_experimental_battery/manifest.json",
    "peak": "peak_six_operator_comparison/manifest.json",
    "controlled": "room_availability_controlled_result/manifest.json",
}


def check_historical_hashes():
    """Verifica hashes e registra entradas ausentes."""

    rows = []

    for study, relative in HISTORICAL_MANIFESTS.items():

        manifest = json.loads(
            (RESULTS / relative).read_text(
                encoding="utf-8-sig"
            )
        )

        hashes = manifest["inputs_sha256"]

        if study == "main":

            paths = {
                ROOT / name: value
                for name, value in hashes.items()
            }

        elif study == "peak":

            paths = {
                RESULTS
                / "room_reduction_13_peak_single_input"
                / name: value

                for name, value in hashes.items()
            }

        else:

            paths = {
                RESULTS
                / "room_availability_controlled_input"
                / condition
                / name: value

                for condition, inputs in hashes.items()
                for name, value in inputs.items()
            }

        for path, expected in paths.items():

            actual = (
                digest(path)
                if path.is_file()
                else None
            )

            if actual is not None and actual != expected:

                raise ValueError(
                    f"Hash historico divergente: {path}"
                )

            rows.append({
                "study": study,
                "path": path.relative_to(ROOT).as_posix(),
                "expected_sha256": expected,
                "observed_sha256": actual,
                "status": (
                    "ok"
                    if actual is not None
                    else "not_in_analysis_export"
                ),
            })

    return pd.DataFrame(rows)


def truth(series):

    return (
        series.astype(str)
        .str.lower()
        .isin(["true", "1"])
    )


def checked_equal(
    left,
    right,
    keys,
    columns=None,
):

    if columns is None:
        columns = list(left.columns)

    pd.testing.assert_frame_equal(
        left[columns]
        .sort_values(keys)
        .reset_index(drop=True),

        right[columns]
        .sort_values(keys)
        .reset_index(drop=True),

        check_dtype=False,
        check_exact=False,
        rtol=1e-10,
        atol=1e-10,
    )


def validate_costs(df):

    assert np.isfinite(
        df.runtime_seconds
    ).all()

    assert df.runtime_seconds.gt(0).all()

    assert df[[
        "total_changes",
        "professor_changes",
        "time_changes",
        "room_changes",
        "changed_sections",
    ]].ge(0).all().all()

    assert df.professor_changes.eq(0).all()

    rc2 = df[
        df.algorithm.str.startswith("maxsat")
    ]

    assert rc2.maxsat_optimal_cost.eq(
        rc2.total_changes
    ).all()

    base = rc2[
        rc2.algorithm == "maxsat-rc2"
    ]

    lex = rc2[
        rc2.algorithm == "maxsat-rc2-lex"
    ]

    assert base.maxsat_weighted_cost.eq(
        base.total_changes
    ).all()

    assert lex.maxsat_secondary_optimal_cost.eq(
        lex.time_changes
    ).all()

    assert lex.maxsat_weighted_cost.eq(
        211 * lex.total_changes
        + lex.time_changes
    ).all()

    if "total_decisions" in df:

        assert df.total_decisions.eq(528).all()

        assert np.allclose(
            df.normalized_hamming_distance,
            df.total_changes / 528,
        )

        assert np.allclose(
            df.hamming_per_perturbation,
            df.total_changes
            / df.perturbation_count,
        )

        assert df.additional_changes.eq(
            df.total_changes
            - df.directly_invalidated_beliefs
        ).all()

        assert df.additional_changes.ge(0).all()

        reiter = df[
            df.algorithm.isin(REITER)
        ]

        assert reiter[
            SAT_METRICS
        ].notna().all().all()

        assert reiter[
            SAT_METRICS
        ].ge(0).all().all()

        assert reiter.sat_solve_calls.eq(
            reiter.sat_sat_results
            + reiter.sat_unsat_results
        ).all()

        assert np.allclose(
            reiter.runtime_seconds,
            reiter.sat_oracle_seconds
            + reiter.non_oracle_seconds,
            atol=1e-5,
        )

        assert rc2[
            SAT_METRICS
        ].isna().all().all(), (
            "Nao confundir metricas indisponiveis com zero"
        )

    group = ["scenario_id"] + (
        ["condition"]
        if "condition" in df
        else []
    )

    assert (
        df[df.algorithm.str.endswith("-lex")]
        .groupby(group)
        .time_changes.nunique()
        .eq(1)
        .all()
    )


def validate_lower(
    df,
    scenarios,
    allocations,
):

    lower = direct_invalidation_table(
        df,
        scenarios,
        allocations,
    )

    recorded = df.drop_duplicates(
        "scenario_id"
    )

    columns = [
        "scenario_id",
        "perturbation_count",
        "directly_invalidated_beliefs",
        "total_changes",
        "additional_changes",
    ]

    checked_equal(
        lower,
        recorded,
        ["scenario_id"],
        columns,
    )

    expected = df[["scenario_id"]].merge(
        lower[columns],
        on="scenario_id",
        validate="many_to_one",
    )

    for column in columns[1:]:

        assert (
            df[column]
            .reset_index(drop=True)
            .eq(expected[column])
            .all()
        ), column

    if "lower_bound_reached" in df:

        assert truth(
            df.lower_bound_reached
        ).eq(
            df.additional_changes.eq(0)
        ).all()

    return lower


def validate_audit(
    df,
    groups,
    n,
    checks,
):

    assert len(df) == n
    assert df.status.eq("ok").all()

    assert not df.duplicated(
        groups + ["check"]
    ).any()

    assert (
        df.groupby(groups)
        .check.apply(set)
        .map(lambda x: x == checks)
        .all()
    )

    if "complete_comparison" in df:

        assert truth(
            df.complete_comparison
        ).all()

        assert df.compared_runs.eq(
            df.expected_runs
        ).all()


def validate_remainders(data):

    q = data["remainders"]
    r = data["removed"]

    assert len(q) == 625

    assert set(q.remainder_index) == set(
        range(625)
    )

    assert truth(q.is_maximum).all()
    assert q.cardinality.eq(524).all()
    assert q.removed_total.eq(4).all()

    assert len(r) == 2500

    assert not r.duplicated([
        "remainder_index",
        "belief_id",
    ]).any()

    assert set(r.remainder_index) == set(
        q.remainder_index
    )

    signatures = (
        r.groupby("remainder_index")
        .belief_id.apply(
            lambda x: tuple(sorted(x))
        )
    )

    assert signatures.is_unique

    assert signatures.map(len).eq(4).all()

    counts = (
        r.groupby([
            "remainder_index",
            "tipo",
        ])
        .size()
        .unstack(fill_value=0)
    )

    counts = counts.reindex(
        columns=[
            "ProfessorAllocationBelief",
            "TimeAllocationBelief",
            "RoomAllocationBelief",
        ],
        fill_value=0,
    )

    counts.columns = [
        "professor_changes",
        "time_changes",
        "room_changes",
    ]

    checked_equal(
        q,
        counts.reset_index(),
        ["remainder_index"],
        ["remainder_index", *counts.columns],
    )

    assert q.professor_changes.eq(0).all()

    assert (
        q.groupby([
            "time_changes",
            "room_changes",
        ])
        .size()
        .to_dict()
        == {
            (0, 4): 144,
            (1, 3): 312,
            (2, 2): 169,
        }
    )

    p = data["peak_scenarios"].iloc[0]
    a = data["peak_allocations"]

    affected = a[
        (a.disciplina == p.disciplina)
        & (a.turma == p.turma)
        & (a.sala == p.sala)
    ]

    direct_ids = {
        (
            f"keep-room::{x.disciplina}::"
            f"{x.turma}::{x.meeting_index}::{x.sala}"
        )
        for x in affected.itertuples()
    }

    assert len(direct_ids) == 2

    assert signatures.map(
        lambda x: direct_ids <= set(x)
    ).all()

    assert truth(r.perturbada).eq(
        (r.disciplina == p.disciplina)
        & (r.turma == p.turma)
    ).all()

    assert truth(r.perturbada).sum() == 1300

    return pd.DataFrame({
        "total_remainders": [625],
        "original_beliefs": [528],
        "maximum_cardinality": [524],
        "removed_per_remainder": [4],
        "direct_invalidations_per_remainder": [2],
        "direct_invalidations_records": [1250],
        "affected_section_records": [1300],
    })


def audit_sources(data):

    s = data["main"]
    peak = data["study3"]
    ctrl = data["study4"]

    verify_runs(
        s,
        100,
        ALGORITHMS,
        ["R22", "R13"],
    )

    verify_runs(
        peak,
        1,
        ALGORITHMS,
    )

    verify_runs(
        ctrl,
        3,
        ALGORITHMS,
        ["R13", "R14"],
    )

    assert len(s) + len(peak) + len(ctrl) == 1242

    for df in (s, peak, ctrl):

        validate_costs(df)

    assert set(s.execution_index) == set(
        range(1, 1201)
    )

    assert s.stage.value_counts().to_dict() == {
        "full": 1176,
        "pilot": 24,
    }

    assert (
        s.loc[
            s.stage == "pilot",
            "execution_index",
        ]
        .sort_values()
        .tolist()
        == list(range(1, 25))
    )

    checked_equal(
        s,
        data["plan"],
        ["execution_index"],
        list(data["plan"].columns),
    )

    meta = data["metadata"]

    assert len(meta) == 200

    assert not meta.duplicated([
        "condition",
        "scenario_id",
    ]).any()

    checked_equal(
        s.drop_duplicates([
            "condition",
            "scenario_id",
        ]),
        meta,
        ["condition", "scenario_id"],
        list(meta.columns),
    )

    expected_checks = {
        "common_primary_optimum",
        "common_lex_optimum",
        "feasibility_consistency",
        *[
            "paired_A_B_" + family
            for family in FAMILIES
        ],
    }

    validate_audit(
        data["main_audit"],
        ["condition", "scenario_id"],
        1200,
        expected_checks,
    )

    validate_audit(
        data["study4_audit"],
        ["condition", "scenario_id"],
        72,
        expected_checks
        | {
            "theoretical_prediction_" + algorithm
            for algorithm in ALGORITHMS
        },
    )

    for runs, audit in [
        (s, data["main_audit"]),
        (ctrl, data["study4_audit"]),
    ]:

        keys = [
            "condition",
            "scenario_id",
            "stage",
        ]

        checked_equal(
            runs[keys].drop_duplicates(),
            audit[keys].drop_duplicates(),
            keys,
        )

    manifest = json.loads(
        (
            RESULTS
            / HISTORICAL_MANIFESTS["main"]
        ).read_text(
            encoding="utf-8-sig"
        )
    )

    checked_equal(
        data["plan"],
        pd.DataFrame(
            manifest["execution_plan"]
        ),
        ["execution_index"],
    )

    checked_equal(
        meta,
        pd.DataFrame(
            manifest["scenario_metadata"]
        ),
        ["condition", "scenario_id"],
    )

    lower = {}

    for condition in ["R22", "R13"]:

        current = s[
            s.condition == condition
        ]

        assert (
            current.drop_duplicates("scenario_id")
            .perturbation_type.value_counts()
            .to_dict()
            == {
                "invalid_time": 50,
                "invalid_room": 50,
            }
        )

        a = data[f"{condition}_allocations"]
        r = data[f"{condition}_rooms"]

        assert len(a) == 210

        assert a[[
            "disciplina",
            "turma",
        ]].drop_duplicates().shape[0] == 108

        assert r.sala.nunique() == int(
            condition[1:]
        )

        lower[condition] = validate_lower(
            current,
            data[f"{condition}_scenarios"],
            a,
        )

    # Mesmas perturbacoes de horario.
    # Os cenarios de sala foram regenerados.

    x = data["R22_scenarios"]
    y = data["R13_scenarios"]

    checked_equal(
        x[x.disruption_type == "invalid_time"],
        y[y.disruption_type == "invalid_time"],
        ["scenario_id", "perturbation_index"],
    )

    assert all(
        not g.reset_index(drop=True).equals(
            y[
                y.scenario_id == sid
            ].reset_index(drop=True)
        )
        for sid, g in x[
            x.disruption_type == "invalid_room"
        ].groupby("scenario_id")
    )

    a = data["R22_allocations"]
    b = data["R13_allocations"]

    keys = [
        "disciplina",
        "turma",
        "meeting_index",
    ]

    checked_equal(
        a,
        b,
        keys,
        [
            c
            for c in a.columns
            if c != "sala"
        ],
    )

    changed = a.merge(
        b,
        on=keys,
        suffixes=("_22", "_13"),
    )

    changed = changed[
        changed.sala_22 != changed.sala_13
    ]

    assert len(changed) == 36

    assert len(
        changed[keys[:2]].drop_duplicates()
    ) == 19

    reassigned = changed.rename(
        columns={
            "horario_22": "horario",
            "sala_22": "sala_original",
            "sala_13": "sala_nova",
        }
    )

    reassigned["meeting_index"] = (
        reassigned["meeting_index"].astype(int)
    )

    checked_equal(
        data["reassignments"],
        reassigned,
        keys,
        list(data["reassignments"].columns),
    )

    # Comparacao controlada: mesma grade original,
    # mesmas perturbacoes e uma sala adicional.

    checked_equal(
        data["controlled_R13_allocations"],
        data["controlled_R14_allocations"],
        keys,
    )

    checked_equal(
        data["R13_allocations"],
        data["controlled_R13_allocations"],
        keys,
    )

    checked_equal(
        data["controlled_R13_scenarios"],
        data["controlled_R14_scenarios"],
        ["scenario_id", "perturbation_index"],
    )

    r13 = set(
        data["controlled_R13_rooms"].sala
    )

    r14 = set(
        data["controlled_R14_rooms"].sala
    )

    assert r13 < r14

    assert r14 - r13 == {
        "BLOCO 2 - SALA 1"
    }

    for condition in ["R13", "R14"]:

        d = ctrl[
            ctrl.condition == condition
        ]

        validate_lower(
            d,
            data[f"controlled_{condition}_scenarios"],
            data[f"controlled_{condition}_allocations"],
        )

        assert d.total_changes.eq(
            4 if condition == "R13" else 2
        ).all()

        assert d.additional_changes.eq(
            2 if condition == "R13" else 0
        ).all()

    cmp = data["study4_comparison"]

    assert len(cmp) == 18
    assert truth(cmp.comparable).all()

    assert cmp.monotonicity_check.eq(
        "ok"
    ).all()

    assert not cmp.duplicated([
        "scenario_id",
        "algorithm",
    ]).any()

    for condition in ["R13", "R14"]:

        current = ctrl[
            ctrl.condition == condition
        ]

        fields = [
            c
            for c in current.columns
            if f"{c}_{condition}" in cmp.columns
        ]

        checked_equal(
            current,
            cmp.rename(
                columns={
                    f"{c}_{condition}": c
                    for c in fields
                }
            ),
            ["scenario_id", "algorithm"],
            [
                "scenario_id",
                "algorithm",
                *fields,
            ],
        )

    assert cmp.total_changes_R14.le(
        cmp.total_changes_R13
    ).all()

    selection = data["study4_selection"].rename(
        columns={
            "course": "disciplina",
            "section": "turma",
            "invalid_room": "sala",
        }
    )

    selcols = [
        "scenario_id",
        "seed",
        "disciplina",
        "turma",
        "sala",
    ]

    ctrl_scenarios = data[
        "controlled_R13_scenarios"
    ].copy()

    ctrl_scenarios["seed"] = (
        ctrl_scenarios.seed.astype(int)
    )

    checked_equal(
        selection,
        ctrl_scenarios,
        ["scenario_id"],
        selcols,
    )

    assert selection.perturbation_count.eq(
        1
    ).all()

    assert selection.directly_invalidated_beliefs.eq(
        2
    ).all()

    peak_pairs = paired_table(peak)

    for side in ["A", "B"]:

        peak_pairs["algorithm_" + side] = (
            peak_pairs.family.map({
                family: next(
                    a
                    for a in ALGORITHMS
                    if family_of(a) == family
                    and a.endswith("-lex") == (side == "B")
                )
                for family in FAMILIES
            })
        )

    checked_equal(
        data["peak_comparison"],
        peak_pairs,
        ["family"],
        list(data["peak_comparison"].columns),
    )

    rem = validate_remainders(data)

    assert len(data["last_tie"]) == 1

    for record, index in [
        (
            peak[
                peak.algorithm == "partial-meet-reiter"
            ].iloc[0],
            0,
        ),
        (
            data["last_tie"].iloc[0],
            624,
        ),
    ]:

        for field in [
            "professor_changes",
            "time_changes",
            "room_changes",
        ]:

            assert record[field] == (
                data["remainders"]
                .set_index("remainder_index")
                .loc[index, field]
            )

    print(
        "Auditoria das fontes: OK | "
        "execucoes: 1242 | remainders: 625"
    )

    return lower, rem


# ============================================================
# 5. Comparacoes pareadas
# ============================================================


def paired_table(df):

    pairs = paired_objectives(df)

    keys = ["scenario_id"] + (
        ["condition"]
        if "condition" in df
        else []
    )

    metadata = [
        c
        for c in [
            "perturbation_type",
            "directly_invalidated_beliefs",
            "additional_changes",
        ]
        if c in df
    ]

    if metadata:

        pairs = pairs.merge(
            df[keys + metadata].drop_duplicates(),
            on=keys,
            validate="many_to_one",
        )

    for side, suffix in [
        ("A", ""),
        ("B", "-lex"),
    ]:

        d = df[
            df.algorithm.str.endswith("-lex")
            == (side == "B")
        ].copy()

        d["family"] = d.algorithm.map(
            family_of
        )

        cols = [
            "room_changes",
            "professor_changes",
            "changed_sections",
        ]

        pairs = pairs.merge(
            d[
                keys + ["family"] + cols
            ].rename(
                columns={
                    c: f"{c}_{side}"
                    for c in cols
                }
            ),
            on=keys + ["family"],
            validate="one_to_one",
        )

    pairs["runtime_ratio_B_A"] = (
        pairs.runtime_seconds_B
        / pairs.runtime_seconds_A
    )

    pairs["runtime_change_pct"] = (
        100 * (
            pairs.runtime_ratio_B_A - 1
        )
    )

    pairs["improved"] = (
        pairs.time_changes_avoided.gt(0)
    )

    return pairs


def pair_statistics(pairs, groups):

    return (
        pairs.groupby(groups)
        .agg(
            pairs=("family", "size"),
            improved=("improved", "sum"),
            time_changes_avoided=(
                "time_changes_avoided",
                "sum",
            ),
            mean_time_changes_avoided=(
                "time_changes_avoided",
                "mean",
            ),
            mean_runtime_A=(
                "runtime_seconds_A",
                "mean",
            ),
            mean_runtime_B=(
                "runtime_seconds_B",
                "mean",
            ),
            mean_paired_delta_seconds=(
                "runtime_delta_B_minus_A",
                "mean",
            ),
            median_paired_delta_seconds=(
                "runtime_delta_B_minus_A",
                "median",
            ),
            median_paired_ratio=(
                "runtime_ratio_B_A",
                "median",
            ),
        )
        .reset_index()
        .assign(
            percent_improved=lambda d: (
                100 * d.improved / d.pairs
            ),
            ratio_of_means=lambda d: (
                d.mean_runtime_B
                / d.mean_runtime_A
            ),
        )
    )


# ============================================================
# 6. Consolidacao das tabelas
# ============================================================


def build_tables(data, lower, rem):

    s = data["main"]
    peak = data["study3"]
    ctrl = data["study4"]

    out = {}

    # --------------------------------------------------------
    # Visao geral dos quatro estudos
    # --------------------------------------------------------

    out["study_overview"] = pd.DataFrame([
        {
            "study": name,
            "runs": len(df),
            "solved": df.status.eq("solved").sum(),
            "blocks": n,
        }
        for name, df, n in [
            ("I", s[s.condition == "R22"], 100),
            ("II", s[s.condition == "R13"], 100),
            ("III", peak, 1),
            ("IV", ctrl, 6),
        ]
    ])

    # --------------------------------------------------------
    # Estudos I e II: analises conjuntas
    # --------------------------------------------------------

    main_pairs = paired_table(s)

    out["main_paired_objectives"] = main_pairs

    out["main_lexicographic_summary"] = (
        pair_statistics(
            main_pairs,
            [
                "condition",
                "perturbation_type",
                "family",
            ],
        )
    )

    out["main_lexicographic_summary_by_condition"] = (
        pair_statistics(
            main_pairs,
            ["condition", "family"],
        )
    )

    out["main_lower_bound"] = pd.concat(
        [
            d.assign(condition=c)
            for c, d in lower.items()
        ],
        ignore_index=True,
    )

    out["main_lower_bound_summary"] = (
        out["main_lower_bound"]
        .groupby([
            "condition",
            "perturbation_type",
        ])
        .agg(
            scenarios=(
                "scenario_id",
                "size",
            ),
            reached=(
                "lower_bound_reached",
                "sum",
            ),
            mean_hd=(
                "total_changes",
                "mean",
            ),
            mean_d0=(
                "directly_invalidated_beliefs",
                "mean",
            ),
            additional_changes_total=(
                "additional_changes",
                "sum",
            ),
        )
        .reset_index()
    )

    out["main_indirect_scenarios"] = (
        out["main_lower_bound"]
        .query("additional_changes > 0")
        .copy()
    )

    out["main_indirect_runs"] = s[
        s.additional_changes > 0
    ][[
        "condition",
        "scenario_id",
        "algorithm",
        "directly_invalidated_beliefs",
        "total_changes",
        "additional_changes",
        "professor_changes",
        "time_changes",
        "room_changes",
        "changed_sections",
        "runtime_seconds",
    ]].copy()

    out["main_indirect_pairs"] = main_pairs[
        main_pairs.additional_changes > 0
    ].copy()

    # --------------------------------------------------------
    # Estudos I e II: analises individuais
    # --------------------------------------------------------

    for num, condition in [
        (1, "R22"),
        (2, "R13"),
    ]:

        prefix = f"study_{num}_"

        d = s[
            s.condition == condition
        ]

        reiter = d[
            d.algorithm.isin(REITER)
        ]

        out[prefix + "runtime"] = (
            runtime_statistics(
                d,
                ["algorithm"],
            )
        )

        out[prefix + "runtime_by_type"] = (
            runtime_statistics(
                d,
                [
                    "algorithm",
                    "perturbation_type",
                ],
            )
        )

        out[prefix + "quality"] = (
            d.groupby([
                "algorithm",
                "perturbation_type",
            ])[[
                "perturbation_count",
                "directly_invalidated_beliefs",
                "total_changes",
                "additional_changes",
                "professor_changes",
                "time_changes",
                "room_changes",
                "changed_sections",
                "normalized_hamming_distance",
                "hamming_per_perturbation",
            ]]
            .mean()
            .reset_index()
        )

        out[prefix + "lower_bound"] = (
            lower[condition]
        )

        out[prefix + "paired_objectives"] = (
            main_pairs[
                main_pairs.condition == condition
            ]
        )

        out[prefix + "sat_metrics"] = (
            reiter.groupby("algorithm")[
                SAT_METRICS
            ]
            .mean()
            .reset_index()
        )

        out[prefix + "sat_metrics_by_type"] = (
            reiter.groupby([
                "algorithm",
                "perturbation_type",
            ])[SAT_METRICS]
            .mean()
            .reset_index()
        )

        out[prefix + "runtime_decomposition"] = (
            reiter.groupby([
                "algorithm",
                "perturbation_type",
            ])[TIME_METRICS]
            .mean()
            .reset_index()
        )

        out[prefix + "cnf_size"] = reiter[[
            "scenario_id",
            "perturbation_type",
            "cnf_clauses",
            "cnf_variables",
        ]].drop_duplicates()

        out[prefix + "room_availability"] = (
            room_availability(
                data[f"{condition}_allocations"],
                data[f"{condition}_rooms"],
            )
        )

    out["study_1_constraint_breakdown"] = (
        data["constraints"].copy()
    )

    out["study_1_eligibility"] = (
        data["eligibility"]
        .status.value_counts()
        .rename_axis("status")
        .reset_index(name="sections")
    )

    out["study_1_preparation"] = (
        data["preparation"].copy()
    )

    out["study_1_scenario_statistics"] = (
        data["scenario_statistics"].copy()
    )

    out["study_2_preparation"] = (
        data["candidates"]
        .drop(columns="rooms_selected")
        .merge(
            data["generation"],
            on="candidate",
            suffixes=("_grade", "_scenarios"),
        )
    )

    # Pareamento entre dominios apenas para InvalidTime,
    # cujas perturbacoes sao identicas.

    t = s[
        s.perturbation_type == "invalid_time"
    ]

    fields = [
        "total_changes",
        "time_changes",
        "runtime_seconds",
        "sat_solve_calls",
    ]

    matched = t.pivot(
        index=["scenario_id", "algorithm"],
        columns="condition",
        values=fields,
    )

    matched.columns = [
        f"{a}_{b}"
        for a, b in matched.columns
    ]

    matched = matched.reset_index()

    for field in fields:

        matched[field + "_delta_R13_R22"] = (
            matched[field + "_R13"]
            - matched[field + "_R22"]
        )

    out["main_matched_invalid_time"] = matched

    # InvalidRoom: comparacao descritiva, sem assumir
    # igualdade entre as perturbacoes R22 e R13.

    out["main_condition_descriptive"] = (
        s.groupby([
            "condition",
            "perturbation_type",
            "algorithm",
        ])
        .agg(
            runs=(
                "status",
                "size",
            ),
            mean_hd=(
                "total_changes",
                "mean",
            ),
            mean_runtime=(
                "runtime_seconds",
                "mean",
            ),
            median_runtime=(
                "runtime_seconds",
                "median",
            ),
            mean_time_changes=(
                "time_changes",
                "mean",
            ),
        )
        .reset_index()
    )

    # --------------------------------------------------------
    # Estudo III: saturacao e remainders
    # --------------------------------------------------------

    q = data["remainders"]

    dist = (
        q.groupby([
            "time_changes",
            "room_changes",
        ])
        .size()
        .rename("remainder_count")
        .reset_index()
    )

    dist["percentage"] = (
        100 * dist.remainder_count / len(q)
    )

    out["study_3_remainder_distribution"] = dist

    out["study_3_remainder_audit"] = rem

    out["study_3_objective_comparison"] = (
        peak.copy()
    )

    out["study_3_paired_objectives"] = (
        paired_table(peak)
    )

    first = peak[
        peak.algorithm == "partial-meet-reiter"
    ].iloc[0]

    last = data["last_tie"].iloc[0]

    out["study_3_tie_breaking"] = pd.DataFrame([
        {
            "selection_policy": policy,
            "selected_index": index,
            **{
                c: row[c]
                for c in [
                    "total_changes",
                    "professor_changes",
                    "time_changes",
                    "room_changes",
                    "changed_sections",
                ]
            },
        }
        for policy, index, row in [
            ("first_maximum", 0, first),
            ("last_maximum", 624, last),
        ]
    ])

    # --------------------------------------------------------
    # Estudo IV: disponibilidade de salas
    # --------------------------------------------------------

    out["study_4_runtime"] = runtime_statistics(
        ctrl,
        ["condition", "algorithm"],
    )

    out["study_4_objective_comparison"] = (
        paired_table(ctrl)
    )

    out["study_4_lexicographic_summary"] = (
        pair_statistics(
            out["study_4_objective_comparison"],
            ["condition", "family"],
        )
    )

    out["study_4_paired_conditions"] = (
        data["study4_comparison"].copy()
    )

    out["study_4_room_availability"] = (
        room_availability(
            data["controlled_R13_allocations"],
            data["controlled_R13_rooms"],
        )
    )

    out["study_4_room_availability_R14"] = (
        room_availability(
            data["controlled_R14_allocations"],
            data["controlled_R14_rooms"],
        )
    )

    reiter = ctrl[
        ctrl.algorithm.isin(REITER)
    ]

    out["study_4_runtime_decomposition"] = (
        reiter.groupby([
            "condition",
            "algorithm",
        ])[TIME_METRICS]
        .mean()
        .reset_index()
    )

    out["study_4_sat_metrics"] = (
        reiter.groupby([
            "condition",
            "algorithm",
        ])[SAT_METRICS]
        .mean()
        .reset_index()
    )

    out["study_4_cnf_size"] = reiter[[
        "condition",
        "scenario_id",
        "cnf_clauses",
        "cnf_variables",
    ]].drop_duplicates()

    means = (
        out["study_4_runtime"]
        .pivot(
            index="algorithm",
            columns="condition",
            values="mean",
        )
        .reindex(ALGORITHMS)
    )

    out["study_4_runtime_reduction"] = (
        pd.DataFrame({
            "algorithm": means.index,
            "mean_R13": means.R13.values,
            "mean_R14": means.R14.values,
            "reduction_percentage": (
                100
                * (means.R13 - means.R14)
                / means.R13
            ).values,
        })
    )

    out["study_4_quality"] = ctrl[[
        "condition",
        "scenario_id",
        "algorithm",
        "total_changes",
        "additional_changes",
        "professor_changes",
        "time_changes",
        "room_changes",
        "changed_sections",
    ]].copy()

    return out


# ============================================================
# 7. Configuracao das figuras
# ============================================================


def configure_plots():

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 11,
        "axes.labelsize": 10,
        "legend.fontsize": 9,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.axisbelow": True,
        "pdf.fonttype": 42,
        "figure.facecolor": "white",
        "savefig.facecolor": "white",
    })


def style_axis(ax):

    ax.grid(
        axis="y",
        alpha=0.20,
        linewidth=0.7,
    )


# ============================================================
# 8. Figuras dos estudos I e II
# ============================================================


def plot_main(data, tables):

    s = data["main"]

    # Figuras 01 e 02: distribuicoes temporais e SAT.

    for (
        metric,
        filename,
        label,
        algorithms,
        log,
    ) in [
        (
            "runtime_seconds",
            "fig01_main_runtime",
            "Tempo de execução (s)",
            ALGORITHMS,
            False,
        ),
        (
            "sat_solve_calls",
            "fig02_main_sat_calls",
            "Consultas SAT (escala logarítmica)",
            REITER,
            True,
        ),
    ]:

        fig, axes = plt.subplots(
            2,
            2,
            figsize=(11, 7),
            sharey=True,
        )

        for i, condition in enumerate([
            "R22",
            "R13",
        ]):

            for j, kind in enumerate([
                "invalid_time",
                "invalid_room",
            ]):

                ax = axes[i, j]

                d = s[
                    (s.condition == condition)
                    & (s.perturbation_type == kind)
                ]

                bp = ax.boxplot(
                    [
                        d[
                            d.algorithm == a
                        ][metric].to_numpy()

                        for a in algorithms
                    ],
                    patch_artist=True,
                    showfliers=True,
                )

                for a, patch in zip(
                    algorithms,
                    bp["boxes"],
                ):

                    patch.set_facecolor(
                        COLORS[family_of(a)]
                    )

                    patch.set_alpha(
                        0.55
                        if a.endswith("-lex")
                        else 0.9
                    )

                ax.set_xticks(
                    range(1, len(algorithms) + 1),
                    [
                        LABELS[a]
                        for a in algorithms
                    ],
                    rotation=25,
                    ha="right",
                )

                ax.set_title(
                    f"{condition} — {TYPES[kind]}"
                )

                if log:
                    ax.set_yscale("log")

                if j == 0:
                    ax.set_ylabel(label)

                style_axis(ax)

        save_figure(filename, fig)

    # Figura 03: limite inferior.

    lower = tables["main_lower_bound"]

    fig, axes = plt.subplots(
        1,
        2,
        figsize=(9, 4),
        sharey=True,
    )

    for ax, condition in zip(
        axes,
        ["R22", "R13"],
    ):

        d = lower[
            lower.condition == condition
        ]

        for k, marker in [
            ("invalid_time", "o"),
            ("invalid_room", "^"),
        ]:

            x = d[
                d.perturbation_type == k
            ]

            ax.scatter(
                x.directly_invalidated_beliefs,
                x.total_changes,
                s=25,
                alpha=0.65,
                marker=marker,
                label=TYPES[k],
            )

        lo = (
            lower.directly_invalidated_beliefs.min()
        )

        hi = lower.total_changes.max()

        ax.plot(
            [lo, hi],
            [lo, hi],
            "--",
            color="gray",
            label="HD = limite inferior",
        )

        ax.set_title(condition)

        ax.set_xlabel(
            "Crenças diretamente invalidadas"
        )

        style_axis(ax)

    axes[0].set_ylabel(
        "Distância de Hamming"
    )

    axes[1].legend(
        frameon=False,
        fontsize=8,
    )

    save_figure(
        "fig03_main_lower_bound",
        fig,
    )

    # Figura 04: ganho lexicografico.

    gains = tables[
        "main_lexicographic_summary"
    ]

    d = (
        gains[
            (gains.condition == "R13")
            & (
                gains.perturbation_type
                == "invalid_room"
            )
        ]
        .set_index("family")
        .reindex(FAMILIES)
    )

    fig, ax = plt.subplots(
        figsize=(6.8, 4)
    )

    bars = ax.bar(
        [
            FAMILY_LABELS[f]
            for f in FAMILIES
        ],
        d.improved,
        color=[
            COLORS[f]
            for f in FAMILIES
        ],
    )

    ax.bar_label(
        bars,
        fmt="%d",
        padding=3,
    )

    ax.set_ylim(0, 10)

    ax.set_ylabel(
        "Cenários beneficiados (de 50)"
    )

    style_axis(ax)

    save_figure(
        "fig04_main_lexicographic_gain",
        fig,
    )

    # Figura 05: alteracoes indiretas.

    p = tables[
        "main_indirect_scenarios"
    ].sort_values("scenario_id")

    fig, ax = plt.subplots(
        figsize=(7.5, 4)
    )

    bars = ax.bar(
        p.scenario_id.str[-3:],
        p.additional_changes,
        color=COLORS["kernel"],
    )

    ax.bar_label(
        bars,
        fmt="%d",
    )

    ax.set_ylim(0, 2.6)

    ax.set_xlabel(
        "Cenário InvalidRoom — R13"
    )

    ax.set_ylabel(
        "Alterações adicionais (HD − D0)"
    )

    style_axis(ax)

    save_figure(
        "fig05_main_indirect_changes",
        fig,
    )

    # Figura 07: composicao das alteracoes no pico.

    p = (
        data["study3"]
        .set_index("algorithm")
        .reindex(ALGORITHMS)
    )

    fig, ax = plt.subplots(
        figsize=(8, 4)
    )

    x = np.arange(len(p))

    ax.bar(
        x,
        p.time_changes,
        label="Horário",
        color=COLORS["kernel"],
    )

    ax.bar(
        x,
        p.room_changes,
        bottom=p.time_changes,
        label="Sala",
        color=COLORS["maxsat"],
    )

    ax.set_xticks(
        x,
        [
            LABELS[a]
            for a in p.index
        ],
        rotation=20,
        ha="right",
    )

    ax.set_ylabel(
        "Crenças alteradas"
    )

    ax.set_ylim(0, 5)

    ax.legend(frameon=False)

    style_axis(ax)

    save_figure(
        "fig07_study3_peak_quality",
        fig,
    )


# ============================================================
# 9. Figuras do estudo III
# ============================================================


def plot_study3_remainders(tables):

    df = tables[
        "study_3_remainder_distribution"
    ]

    fig, ax = plt.subplots(
        figsize=(6.2, 4.2)
    )

    labels = [
        f"{int(t)} horário(s)\n{int(r)} sala(s)"
        for t, r in zip(
            df["time_changes"],
            df["room_changes"],
        )
    ]

    bars = ax.bar(
        labels,
        df["remainder_count"],
        color=COLORS["kernel"],
        width=0.6,
    )

    for bar, count, percentage in zip(
        bars,
        df["remainder_count"],
        df["percentage"],
    ):

        ax.annotate(
            f"{count}\n({percentage:.1f}%)",
            (
                bar.get_x()
                + bar.get_width() / 2,
                bar.get_height(),
            ),
            xytext=(0, 5),
            textcoords="offset points",
            ha="center",
            va="bottom",
        )

    ax.set_ylabel(
        "Quantidade de remainders"
    )

    ax.set_ylim(
        0,
        df["remainder_count"].max() * 1.23,
    )

    style_axis(ax)

    save_figure(
        "fig06_study3_remainder_distribution",
        fig,
    )


# ============================================================
# 10. Figuras do estudo IV
# ============================================================


def plot_study4_lexicographic_gain(tables):

    df = tables[
        "study_4_objective_comparison"
    ]

    df = df[
        df["condition"] == "R13"
    ]

    pivot = df.pivot(
        index="scenario_id",
        columns="family",
        values="time_changes_avoided",
    ).reindex(columns=FAMILIES)

    fig, ax = plt.subplots(
        figsize=(7.0, 4.2)
    )

    x = np.arange(len(pivot))
    width = 0.23

    for i, family in enumerate(FAMILIES):

        bars = ax.bar(
            x + (i - 1) * width,
            pivot[family],
            width=width,
            color=COLORS[family],
            label=FAMILY_LABELS[family],
        )

        ax.bar_label(
            bars,
            fmt="%d",
            padding=3,
            fontsize=9,
        )

    ax.set_xticks(
        x,
        [
            f"Peak {name.rsplit('-', 1)[-1]}"
            for name in pivot.index
        ],
    )

    ax.set_ylim(
        0,
        max(1, pivot.to_numpy().max()) + 0.5,
    )

    ax.set_ylabel(
        "Mudanças de horário evitadas"
    )

    ax.legend(
        frameon=False,
        loc="upper right",
    )

    style_axis(ax)

    save_figure(
        "fig08_study4_lexicographic_gain",
        fig,
    )


def plot_room_availability(tables):

    df = tables[
        "study_4_room_availability"
    ]

    fig, ax = plt.subplots(
        figsize=(6.8, 4.2)
    )

    colors = [
        "#B45B55"
        if value == 0
        else COLORS["kernel"]

        for value in df["free_alternatives"]
    ]

    bars = ax.bar(
        df["free_alternatives"],
        df["meeting_count"],
        width=0.7,
        color=colors,
    )

    ax.bar_label(
        bars,
        padding=3,
        fontsize=9,
    )

    ax.set_xticks(range(13))

    ax.set_ylim(
        0,
        df["meeting_count"].max() * 1.15,
    )

    ax.set_xlabel(
        "Salas alternativas livres"
    )

    ax.set_ylabel(
        "Quantidade de encontros"
    )

    style_axis(ax)

    save_figure(
        "fig09_room_availability",
        fig,
    )


def plot_study4_runtime(tables):

    df = tables["study_4_runtime"]

    fig, ax = plt.subplots(
        figsize=(8.5, 4.8)
    )

    x = np.arange(len(ALGORITHMS))
    width = 0.35

    for condition, offset in [
        ("R13", -width / 2),
        ("R14", width / 2),
    ]:

        current = (
            df[
                df["condition"] == condition
            ]
            .set_index("algorithm")
            .reindex(ALGORITHMS)
        )

        ax.bar(
            x + offset,
            current["mean"],
            yerr=current["std"],
            width=width,
            capsize=3,
            color=COLORS[condition],
            label=condition,
        )

    ax.set_xticks(
        x,
        [
            LABELS[a]
            for a in ALGORITHMS
        ],
        rotation=20,
        ha="right",
    )

    ax.set_ylabel(
        "Tempo médio de execução (s)"
    )

    ax.legend(frameon=False)

    style_axis(ax)

    save_figure(
        "fig10_study4_runtime",
        fig,
    )


def plot_study4_sat_calls(tables):

    df = tables[
        "study_4_sat_metrics"
    ]

    algorithms = BASELINE[:2]

    fig, ax = plt.subplots(
        figsize=(6.3, 4.5)
    )

    x = np.arange(len(algorithms))
    width = 0.32

    for condition, offset in [
        ("R13", -width / 2),
        ("R14", width / 2),
    ]:

        current = (
            df[
                df["condition"] == condition
            ]
            .set_index("algorithm")
            .reindex(algorithms)
        )

        values = current[
            "sat_solve_calls"
        ].to_numpy()

        bars = ax.bar(
            x + offset,
            values,
            width=width,
            color=COLORS[condition],
            label=condition,
        )

        ax.bar_label(
            bars,
            fmt="%.0f",
            padding=4,
        )

    ax.set_yscale("log")
    ax.set_ylim(1, 15000)

    ax.set_xticks(
        x,
        [
            LABELS[a]
            for a in algorithms
        ],
    )

    ax.set_ylabel(
        "Consultas SAT (escala logarítmica)"
    )

    ax.legend(frameon=False)

    style_axis(ax)

    save_figure(
        "fig11_study4_sat_calls_log",
        fig,
    )


def plot_study4_runtime_decomposition(tables):

    df = tables[
        "study_4_runtime_decomposition"
    ]

    algorithms = REITER

    rows = []

    for algorithm in algorithms:

        for condition in ("R13", "R14"):

            row = df[
                (df["algorithm"] == algorithm)
                & (df["condition"] == condition)
            ].iloc[0]

            rows.append(row)

    current = pd.DataFrame(rows)

    labels = [
        f"{LABELS[a]}\n{c}"
        for a, c in zip(
            current["algorithm"],
            current["condition"],
        )
    ]

    oracle = current[
        "sat_oracle_seconds"
    ].to_numpy()

    non_oracle = current[
        "non_oracle_seconds"
    ].to_numpy()

    fig, ax = plt.subplots(
        figsize=(9.0, 4.8)
    )

    x = np.arange(len(labels))

    ax.bar(
        x,
        oracle,
        color=COLORS["oracle"],
        label="Tempo no oráculo SAT",
    )

    ax.bar(
        x,
        non_oracle,
        bottom=oracle,
        color=COLORS["non_oracle"],
        label="Tempo fora do oráculo",
    )

    ax.set_xticks(
        x,
        labels,
        rotation=15,
        ha="right",
    )

    ax.set_ylabel(
        "Tempo médio de execução (s)"
    )

    ax.legend(frameon=False)

    style_axis(ax)

    save_figure(
        "fig12_study4_runtime_decomposition",
        fig,
    )


# ============================================================
# 11. Interface principal
# ============================================================


def main():

    global ROOT
    global RESULTS
    global OUTPUT
    global TABLES
    global FIGURES

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--check-only",
        action="store_true",
        help=(
            "Valida fontes e constroi "
            "tabelas em memoria."
        ),
    )

    parser.add_argument(
        "--root",
        type=Path,
        default=ROOT,
        help=(
            "Raiz do repositorio ou "
            "da exportacao de analise."
        ),
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help=(
            "Nova pasta de analise; "
            "nunca sobrescreve."
        ),
    )

    parser.add_argument(
        "--require-all-historical-inputs",
        action="store_true",
        help=(
            "Exige todos os arquivos dos "
            "manifestos historicos "
            "(use no repositorio completo)."
        ),
    )

    args = parser.parse_args()

    ROOT = args.root.resolve()

    RESULTS = ROOT / "results"

    OUTPUT = (
        args.output_dir
        or RESULTS / "final_analysis_v2"
    ).resolve()

    TABLES = OUTPUT / "tables"
    FIGURES = OUTPUT / "figures"

    if not args.check_only and OUTPUT.exists():

        raise FileExistsError(OUTPUT)

    source_paths = {
        RESULTS / p
        for p in [
            *SOURCES.values(),
            *HISTORICAL_MANIFESTS.values(),
        ]
    }

    historic = check_historical_hashes()

    if (
        args.require_all_historical_inputs
        and not historic.status.eq("ok").all()
    ):

        raise FileNotFoundError(
            historic.loc[
                historic.status != "ok",
                "path",
            ].tolist()
        )

    source_paths.update(
        ROOT / p
        for p in historic.loc[
            historic.status == "ok",
            "path",
        ]
    )

    hashes = {
        p.relative_to(ROOT).as_posix(): digest(p)
        for p in sorted(source_paths)
    }

    data = read_sources()

    lower, rem = audit_sources(data)

    tables = build_tables(
        data,
        lower,
        rem,
    )

    tables["historical_input_hash_audit"] = (
        historic
    )

    print(
        "\n=== LIMITE INFERIOR ===\n"
        + tables[
            "main_lower_bound_summary"
        ].to_string(index=False)
    )

    print(
        "\n=== GANHO LEXICOGRAFICO ===\n"
        + tables[
            "main_lexicographic_summary"
        ]
        .round(4)
        .to_string(index=False)
    )

    print(
        "\n=== HASHES HISTORICOS ===\n"
        + historic.status.value_counts().to_string()
    )

    print(
        "Tabelas consolidadas:",
        len(tables),
    )

    if not args.check_only:

        TABLES.mkdir(
            parents=True,
            exist_ok=False,
        )

        FIGURES.mkdir(
            exist_ok=False
        )

        for name, df in tables.items():

            write_table(name, df)

        configure_plots()

        plot_main(
            data,
            tables,
        )

        plot_study3_remainders(
            tables
        )

        plot_study4_lexicographic_gain(
            tables
        )

        plot_room_availability(
            tables
        )

        plot_study4_runtime(
            tables
        )

        plot_study4_sat_calls(
            tables
        )

        plot_study4_runtime_decomposition(
            tables
        )

    # Confirma que nenhuma fonte foi modificada.

    for path, expected in hashes.items():

        assert digest(
            ROOT / path
        ) == expected, path

    if args.check_only:

        print(
            "Validacao da analise: OK | "
            "Nenhum arquivo foi gerado."
        )

        return

    # --------------------------------------------------------
    # Manifesto de proveniencia da analise
    # --------------------------------------------------------

    manifest = {
        "study": "final_analysis",
        "main_experimental_runs": 1242,
        "study_counts": {
            "I": 600,
            "II": 600,
            "III": 6,
            "IV": 36,
        },
        "remainders": 625,
        "regression_runs_included": 0,
        "tie_breaking_extra_runs_included": 0,
        "sources": hashes,
        "source_git_head": git_output(
            "rev-parse",
            "HEAD",
        ),
        "source_git_status": git_output(
            "status",
            "--short",
        ),
        "analysis_script_sha256": digest(
            Path(__file__)
        ),
        "python_version": platform.python_version(),
        "pandas_version": pd.__version__,
        "numpy_version": np.__version__,
        "matplotlib_version": matplotlib.__version__,
        "historical_inputs_missing_from_export": (
            historic.loc[
                historic.status != "ok",
                "path",
            ].tolist()
        ),
        "generated_files": {
            p.relative_to(OUTPUT).as_posix(): digest(p)

            for p in sorted([
                *TABLES.glob("*.csv"),
                *FIGURES.glob("*"),
            ])
        },
    }

    (OUTPUT / "manifest.json").write_text(
        json.dumps(
            manifest,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print(
        "ANALISE FINAL CONCLUIDA | "
        "1242 execucoes | fontes preservadas: OK"
    )

    print(
        "Tabelas:",
        len(list(TABLES.glob("*.csv"))),
        "Figuras PDF:",
        len(list(FIGURES.glob("*.pdf"))),
        "Figuras PNG:",
        len(list(FIGURES.glob("*.png"))),
    )

    print("Diretorio:", OUTPUT)


if __name__ == "__main__":

    main()
