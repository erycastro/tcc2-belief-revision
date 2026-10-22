import argparse
from pathlib import Path

import pandas as pd

from timetable_revision.domain.allocation_beliefs import (
    AllocationDecisionBeliefBase,
)
from timetable_revision.encoding.allocation_beliefs import (
    AllocationDecisionBeliefEncoder,
)
from timetable_revision.encoding.allocation_constraints import (
    AllocationDecisionHardConstraintEncoder,
)
from timetable_revision.encoding.allocation_variables import (
    AllocationDecisionVariableMap,
)
from timetable_revision.io.sigaa_dataframe import (
    build_professor_decision_candidates,
    build_room_decision_candidates,
    build_time_decision_candidates,
)


def _load_csv(
    path: Path,
) -> pd.DataFrame:
    return pd.read_csv(
        path,
        sep=";",
        encoding="utf-8-sig",
    )


def _prepare_allocations(
    dataframe: pd.DataFrame,
) -> pd.DataFrame:
    allocations = dataframe.copy()

    if (
        "docente_atual"
        not in allocations.columns
        and "docente"
        in allocations.columns
    ):
        allocations = allocations.rename(
            columns={
                "docente": "docente_atual",
            }
        )

    return allocations


def analyze_constraint_breakdown(
    experiment_dir: Path,
) -> tuple[
    pd.DataFrame,
    pd.DataFrame,
]:
    allocations = _prepare_allocations(
        _load_csv(
            experiment_dir
            / "input_allocations.csv"
        )
    )

    preferences = _load_csv(
        experiment_dir
        / "input_preferences.csv"
    )

    rooms = _load_csv(
        experiment_dir
        / "input_rooms.csv"
    )

    professor_candidates = (
        build_professor_decision_candidates(
            allocations,
            preferences,
        )
    )

    time_candidates = (
        build_time_decision_candidates(
            allocations
        )
    )

    room_candidates = (
        build_room_decision_candidates(
            allocations,
            rooms,
        )
    )

    variable_map = (
        AllocationDecisionVariableMap(
            professor_candidates,
            time_candidates,
            room_candidates,
        )
    )

    encoder = (
        AllocationDecisionHardConstraintEncoder(
            professor_candidates,
            time_candidates,
            variable_map,
            room_candidates,
        )
    )

    category_clauses = {
        "professor_conflicts":
            encoder._encode_professor_conflicts(),

        "exactly_one_professor":
            encoder
            ._encode_exactly_one_professor_per_section(),

        "exactly_one_time":
            encoder
            ._encode_exactly_one_time_per_meeting(),

        "distinct_times_within_section":
            encoder
            ._encode_distinct_times_within_section(),

        "exactly_one_room":
            encoder
            ._encode_exactly_one_room_per_meeting(),

        "room_conflicts":
            encoder._encode_room_conflicts(),
    }

    belief_base = (
        AllocationDecisionBeliefBase
        .from_allocations(
            allocations
        )
    )

    belief_encoder = (
        AllocationDecisionBeliefEncoder(
            belief_base,
            variable_map,
        )
    )

    belief_clauses = (
        belief_encoder.encode()
    )

    rows = []

    for (
        category,
        clauses,
    ) in category_clauses.items():
        rows.append(
            {
                "category": category,
                "clauses": len(clauses),
            }
        )

    rows.append(
        {
            "category": "belief_clauses",
            "clauses": len(
                belief_clauses
            ),
        }
    )

    breakdown = pd.DataFrame(
        rows
    )

    base_total = int(
        breakdown[
            "clauses"
        ].sum()
    )

    breakdown[
        "percentage_of_base"
    ] = (
        breakdown["clauses"]
        / base_total
        * 100.0
    )

    summary_path = (
        experiment_dir
        / "summary.csv"
    )

    if summary_path.exists():
        summary = _load_csv(
            summary_path
        )

        scenarios = (
            summary[
                [
                    "scenario_id",
                    "perturbation_type",
                    "cnf_clauses",
                ]
            ]
            .drop_duplicates()
            .copy()
        )

        scenarios[
            "base_clauses"
        ] = base_total

        scenarios[
            "perturbation_clauses"
        ] = (
            scenarios[
                "cnf_clauses"
            ].astype(int)
            - base_total
        )

    else:
        scenarios = pd.DataFrame(
            columns=[
                "scenario_id",
                "perturbation_type",
                "cnf_clauses",
                "base_clauses",
                "perturbation_clauses",
            ]
        )

    return (
        breakdown,
        scenarios,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Decompõe a CNF room-aware "
            "por categoria de restrição."
        )
    )

    parser.add_argument(
        "--experiment-dir",
        type=Path,
        required=True,
    )

    args = parser.parse_args()

    (
        breakdown,
        scenarios,
    ) = analyze_constraint_breakdown(
        args.experiment_dir
    )

    output_path = (
        args.experiment_dir
        / "constraint_breakdown.csv"
    )

    breakdown.to_csv(
        output_path,
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    scenario_path = (
        args.experiment_dir
        / "constraint_breakdown_scenarios.csv"
    )

    scenarios.to_csv(
        scenario_path,
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    print()
    print(
        "CNF por categoria:"
    )
    print()

    print(
        breakdown
        .sort_values(
            "clauses",
            ascending=False,
            kind="stable",
        )
        .to_string(
            index=False
        )
    )

    print()

    print(
        "Total base sem perturbações:",
        int(
            breakdown[
                "clauses"
            ].sum()
        ),
    )

    if not scenarios.empty:
        print()
        print(
            "Cláusulas por cenário:"
        )
        print()

        print(
            scenarios.to_string(
                index=False
            )
        )

    print()
    print(
        "Resultados salvos em:",
        output_path,
    )


if __name__ == "__main__":
    main()