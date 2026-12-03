
"""Estudo III: analise dos remainders e politica de desempate."""

import argparse
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import pandas as pd

from timetable_revision.application.allocation_revision_pipeline import (
    run_allocation_decision_revision,
)
from timetable_revision.domain.allocation_beliefs import (
    ProfessorAllocationBelief,
    RoomAllocationBelief,
    TimeAllocationBelief,
)
from timetable_revision.domain.allocation_perturbations import (
    InvalidRoom,
)
from timetable_revision.experiments.run_peak_six_operator_comparison import (
    INPUT_DIR,
    SCENARIO_ID,
    SEED,
    _load_inputs,
)
from timetable_revision.experiments.validation import (
    _change_details,
)
from timetable_revision.revision.partial_meet_reiter import (
    ReiterPartialMeetRevision,
)
from timetable_revision.sat.pysat_oracle import (
    PySATOracle,
)


HISTORICAL_REMAINDERS = Path(
    "results/peak_partial_meet_remainder_analysis"
)

HISTORICAL_FIRST = Path(
    "results/peak_six_operator_comparison/summary.csv"
)

HISTORICAL_LAST = Path(
    "results/peak_partial_meet_last_tie/summary.csv"
)

INPUT_FILES = (
    "input_sigaa.csv",
    "input_preferences.csv",
    "input_rooms.csv",
    "input_allocations.csv",
    "scenarios.csv",
)


# ============================================================
# Operadores exclusivamente experimentais
# ============================================================


class RecordingPartialMeet(ReiterPartialMeetRevision):
    """Preserva o operador original e captura seu resultado."""

    def revise(self, clauses, belief_encoder):

        self.original_beliefs = tuple(
            belief_encoder.belief_for_selector(selector)
            for selector in belief_encoder.assumptions
        )

        self.revision_result = super().revise(
            clauses,
            belief_encoder,
        )

        return self.revision_result


class LastMaximumPartialMeet(RecordingPartialMeet):
    """Seleciona o ultimo remainder de cardinalidade maxima."""

    @staticmethod
    def _select_remainder(remainders):

        if not remainders:
            raise RuntimeError(
                "Nenhum remainder consistente."
            )

        return max(
            reversed(remainders),
            key=len,
        )


# ============================================================
# Funcoes auxiliares
# ============================================================


def digest(path):

    return sha256(
        Path(path).read_bytes()
    ).hexdigest()


def write_csv(dataframe, path):

    dataframe.to_csv(
        path,
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )


def read_csv(path):

    return pd.read_csv(
        path,
        sep=";",
        encoding="utf-8-sig",
        dtype={
            "disciplina": str,
            "turma": str,
        },
    )


def input_hashes():

    return {
        name: digest(INPUT_DIR / name)
        for name in INPUT_FILES
    }


def directly_invalidated(belief, perturbation):

    return (
        isinstance(
            belief,
            RoomAllocationBelief,
        )
        and belief.course_code
        == perturbation.course_code
        and belief.section_code
        == perturbation.section_code
        and belief.room
        == perturbation.room
    )


def belongs_to_affected_section(belief, perturbation):

    return (
        belief.course_code
        == perturbation.course_code
        and belief.section_code
        == perturbation.section_code
    )


def belief_counts(beliefs):

    counts = {
        "professor_changes": 0,
        "time_changes": 0,
        "room_changes": 0,
    }

    for belief in beliefs:

        if isinstance(
            belief,
            ProfessorAllocationBelief,
        ):
            counts["professor_changes"] += 1

        elif isinstance(
            belief,
            TimeAllocationBelief,
        ):
            counts["time_changes"] += 1

        elif isinstance(
            belief,
            RoomAllocationBelief,
        ):
            counts["room_changes"] += 1

        else:
            raise TypeError(
                type(belief).__name__
            )

    return counts


# ============================================================
# Execucao do operador
# ============================================================


def execute_policy(operator_class, policy, inputs):

    sigaa, preferences, rooms, allocations, perturbations = (
        inputs
    )

    print(
        f"\nExecutando politica: {policy}",
        flush=True,
    )

    oracle = PySATOracle()

    operator = operator_class(oracle)

    start = perf_counter()

    try:

        result = run_allocation_decision_revision(
            sigaa=sigaa,
            preferences=preferences,
            rooms=rooms,
            original_allocations=allocations,
            perturbations=perturbations,
            operator=operator,
            max_shift_minutes=None,
        )

        elapsed = perf_counter() - start

    finally:

        oracle.close()

    logical_result = operator.revision_result

    original = operator.original_beliefs

    remainders = logical_result.remainders

    maximum = max(
        len(remainder)
        for remainder in remainders
    )

    maximum_indices = [
        index
        for index, remainder in enumerate(remainders)
        if len(remainder) == maximum
    ]

    selected_index = (
        maximum_indices[0]
        if policy == "first_maximum"
        else maximum_indices[-1]
    )

    selected = remainders[selected_index]

    assert (
        set(selected)
        == set(logical_result.selected_remainder)
    )

    removed = (
        set(original)
        - set(selected)
    )

    assert (
        removed
        == set(logical_result.removed_beliefs)
    )

    counts = belief_counts(removed)

    hd = result.hamming_distance

    assert hd.total == len(removed)

    assert hd.professor_changes == (
        counts["professor_changes"]
    )

    assert hd.time_changes == (
        counts["time_changes"]
    )

    assert hd.room_changes == (
        counts["room_changes"]
    )

    details = _change_details(
        allocations,
        result.revised_allocations,
    )

    changed_sections = len(
        details[
            ["disciplina", "turma"]
        ].drop_duplicates()
    )

    summary = {
        "scenario_id": SCENARIO_ID,
        "seed": SEED,
        "algorithm": "partial-meet-reiter",
        "selection_policy": policy,
        "status": "solved",
        "runtime_seconds": elapsed,
        "remainder_count": len(remainders),
        "selected_remainder_index": selected_index,
        "selected_cardinality": len(selected),
        "total_decisions": len(original),
        "total_changes": hd.total,
        "professor_changes": hd.professor_changes,
        "time_changes": hd.time_changes,
        "room_changes": hd.room_changes,
        "changed_sections": changed_sections,
    }

    print(
        f"Remainders: {len(remainders)} | "
        f"HD: {hd.total} | "
        f"Horarios: {hd.time_changes} | "
        f"Salas: {hd.room_changes} | "
        f"Turmas: {changed_sections}",
        flush=True,
    )

    return {
        "original_beliefs": original,
        "remainders": remainders,
        "summary": summary,
        "revised_allocations": (
            result.revised_allocations
        ),
        "changes": details,
    }


# ============================================================
# Analise dos remainders
# ============================================================


def analyze_remainders(execution, perturbation):

    original = execution["original_beliefs"]

    original_set = set(original)

    remainders = execution["remainders"]

    assert len(original) == 528
    assert len(original_set) == 528
    assert len(remainders) == 625

    maximum = max(
        len(remainder)
        for remainder in remainders
    )

    direct = {
        belief
        for belief in original
        if directly_invalidated(
            belief,
            perturbation,
        )
    }

    assert len(direct) == 2

    quality_rows = []
    removed_rows = []
    unique_remainders = set()

    for index, remainder in enumerate(remainders):

        retained = set(remainder)

        assert len(retained) == len(remainder)

        assert retained <= original_set

        signature = frozenset(retained)

        assert signature not in unique_remainders

        unique_remainders.add(signature)

        removed = [
            belief
            for belief in original
            if belief not in retained
        ]

        assert direct <= set(removed)

        counts = belief_counts(removed)

        quality_rows.append({
            "remainder_index": index,
            "cardinality": len(remainder),
            "removed_total": len(removed),
            **counts,
            "is_maximum": (
                len(remainder) == maximum
            ),
        })

        for belief in removed:

            removed_rows.append({
                "remainder_index": index,
                "belief_id": belief.id,
                "tipo": type(belief).__name__,
                "disciplina": belief.course_code,
                "turma": belief.section_code,
                "meeting_index": getattr(
                    belief,
                    "meeting_index",
                    None,
                ),
                # Preserva o significado historico.
                "perturbada": (
                    belongs_to_affected_section(
                        belief,
                        perturbation,
                    )
                ),
                # Distingue invalidacao direta.
                "diretamente_invalidada": (
                    directly_invalidated(
                        belief,
                        perturbation,
                    )
                ),
            })

    quality = pd.DataFrame(quality_rows)

    removed = pd.DataFrame(removed_rows)

    assert quality["cardinality"].eq(524).all()
    assert quality["removed_total"].eq(4).all()
    assert quality["professor_changes"].eq(0).all()
    assert quality["is_maximum"].all()

    assert len(removed) == 2500

    assert int(
        removed["diretamente_invalidada"].sum()
    ) == 1250

    distribution = (
        quality.groupby(
            [
                "professor_changes",
                "time_changes",
                "room_changes",
            ]
        )
        .size()
        .rename("remainder_count")
        .reset_index()
    )

    distribution["percentage"] = (
        100
        * distribution["remainder_count"]
        / len(quality)
    )

    observed = {
        (
            row.professor_changes,
            row.time_changes,
            row.room_changes,
        ): row.remainder_count

        for row in distribution.itertuples(
            index=False
        )
    }

    expected = {
        (0, 0, 4): 144,
        (0, 1, 3): 312,
        (0, 2, 2): 169,
    }

    assert observed == expected, observed

    return quality, removed, distribution


# ============================================================
# Comparacao com os resultados historicos
# ============================================================


def remainder_signatures(removed):

    return Counter(
        tuple(sorted(group["belief_id"]))
        for _, group in removed.groupby(
            "remainder_index"
        )
    )


def compare_historical(quality, removed, tie):

    historical_quality = read_csv(
        HISTORICAL_REMAINDERS
        / "remainder_quality.csv"
    )

    historical_removed = read_csv(
        HISTORICAL_REMAINDERS
        / "remainder_removed_beliefs.csv"
    )

    assert (
        remainder_signatures(removed)
        == remainder_signatures(historical_removed)
    ), "Conjuntos de crencas removidas divergentes."

    quality_columns = [
        "cardinality",
        "removed_total",
        "professor_changes",
        "time_changes",
        "room_changes",
        "is_maximum",
    ]

    assert Counter(
        quality[quality_columns].itertuples(
            index=False,
            name=None,
        )
    ) == Counter(
        historical_quality[
            quality_columns
        ].itertuples(
            index=False,
            name=None,
        )
    )

    # Verifica separadamente a ordem de enumeracao.
    indexed_equal = (
        quality.equals(historical_quality)
        and removed[
            historical_removed.columns
        ].equals(historical_removed)
    )

    historical_first = read_csv(
        HISTORICAL_FIRST
    )

    historical_first = historical_first[
        historical_first["algorithm"]
        == "partial-meet-reiter"
    ]

    historical_last = read_csv(
        HISTORICAL_LAST
    )

    assert len(historical_first) == 1
    assert len(historical_last) == 1

    columns = [
        "total_changes",
        "professor_changes",
        "time_changes",
        "room_changes",
        "changed_sections",
    ]

    for index, historical in enumerate(
        [
            historical_first,
            historical_last,
        ]
    ):

        for column in columns:

            assert (
                int(tie.iloc[index][column])
                == int(historical.iloc[0][column])
            ), (
                tie.iloc[index]["selection_policy"],
                column,
            )

    print("\n=== COMPARACAO HISTORICA ===")

    print("Conjuntos dos 625 remainders: OK")
    print("Distribuicao qualitativa: OK")
    print("Politicas de desempate: OK")

    print(
        "Enumeracao na mesma ordem:",
        "SIM" if indexed_equal else "NAO",
    )

    return {
        "remainder_sets_equal": True,
        "quality_distribution_equal": True,
        "tie_breaking_equal": True,
        "indexed_tables_equal": indexed_equal,
    }


# ============================================================
# Interface principal
# ============================================================


def main():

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
    )

    parser.add_argument(
        "--compare-historical",
        action="store_true",
        help="Compara os novos resultados com os originais.",
    )

    args = parser.parse_args()

    if not args.check_only:

        if args.output_dir is None:
            parser.error(
                "--output-dir e obrigatorio."
            )

        if args.output_dir.exists():
            parser.error(
                "A pasta de saida ja existe."
            )

    before = input_hashes()

    inputs = _load_inputs()

    sigaa, preferences, rooms, allocations, perturbations = (
        inputs
    )

    assert len(perturbations) == 1

    perturbation = perturbations[0]

    assert isinstance(
        perturbation,
        InvalidRoom,
    )

    if args.compare_historical:

        for path in (
            HISTORICAL_REMAINDERS
            / "remainder_quality.csv",

            HISTORICAL_REMAINDERS
            / "remainder_removed_beliefs.csv",

            HISTORICAL_FIRST,

            HISTORICAL_LAST,
        ):

            if not path.is_file():
                raise FileNotFoundError(path)

    if args.check_only:

        print("Cenario:", SCENARIO_ID)
        print("Seed:", SEED)
        print("Turmas:", len(sigaa))
        print("Encontros:", len(allocations))
        print("Salas:", rooms["sala"].nunique())
        print("Perturbacoes:", len(perturbations))
        print("Entradas experimentais: OK")
        print("Nenhum operador foi executado.")

        return

    first = execute_policy(
        RecordingPartialMeet,
        "first_maximum",
        inputs,
    )

    quality, removed, distribution = (
        analyze_remainders(
            first,
            perturbation,
        )
    )

    last = execute_policy(
        LastMaximumPartialMeet,
        "last_maximum",
        inputs,
    )

    assert (
        set(first["original_beliefs"])
        == set(last["original_beliefs"])
    )

    assert {
        frozenset(remainder)
        for remainder in first["remainders"]
    } == {
        frozenset(remainder)
        for remainder in last["remainders"]
    }

    tie = pd.DataFrame([
        first["summary"],
        last["summary"],
    ])

    assert tie["total_changes"].eq(4).all()
    assert tie["professor_changes"].eq(0).all()

    assert tie["time_changes"].tolist() == [0, 2]

    assert tie["room_changes"].tolist() == [4, 2]

    comparison = None

    if args.compare_historical:

        comparison = compare_historical(
            quality,
            removed,
            tie,
        )

    after = input_hashes()

    assert before == after

    output = args.output_dir.resolve()

    output.mkdir(
        parents=True,
        exist_ok=False,
    )

    write_csv(
        quality,
        output / "remainder_quality.csv",
    )

    write_csv(
        removed,
        output / "remainder_removed_beliefs.csv",
    )

    write_csv(
        distribution,
        output / "remainder_distribution.csv",
    )

    write_csv(
        tie,
        output / "tie_breaking.csv",
    )

    for execution in (first, last):

        policy = execution[
            "summary"
        ]["selection_policy"]

        write_csv(
            execution["revised_allocations"],
            output / f"{policy}_revised_allocations.csv",
        )

        write_csv(
            execution["changes"],
            output / f"{policy}_changes.csv",
        )

    source = Path(
        "src/timetable_revision"
    )

    manifest = {
        "scenario_id": SCENARIO_ID,
        "seed": SEED,
        "max_shift_minutes": None,
        "inputs_sha256": before,
        "runner_sha256": digest(__file__),
        "source_sha256": {
            path.relative_to(source).as_posix(): (
                digest(path)
            )
            for path in sorted(
                source.rglob("*.py")
            )
        },
        "historical_comparison": comparison,
        "outputs_sha256": {
            path.name: digest(path)
            for path in sorted(
                output.glob("*.csv")
            )
        },
        "column_semantics": {
            "perturbada": (
                "Crenca da turma diretamente atingida."
            ),
            "diretamente_invalidada": (
                "Crenca de sala proibida pela perturbacao."
            ),
        },
    }

    (output / "manifest.json").write_text(
        json.dumps(
            manifest,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("\n=== DISTRIBUICAO DOS REMAINDERS ===")

    print(
        distribution.to_string(
            index=False
        )
    )

    print("\n=== POLITICAS DE DESEMPATE ===")

    print(
        tie.to_string(
            index=False
        )
    )

    print("\n=== RESULTADO ===")

    print("Remainders unicos:", len(quality))
    print("Registros de crencas removidas:", len(removed))
    print("Cardinalidade maxima: 524")
    print("Invalidacoes diretas por remainder: 2")
    print("HD minima: 4")
    print("Entradas originais preservadas: OK")
    print("Resultados salvos em:", output)


if __name__ == "__main__":
    main()
