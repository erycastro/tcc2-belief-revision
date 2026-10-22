from dataclasses import asdict, dataclass
from pathlib import Path
from time import perf_counter

import pandas as pd

from timetable_revision.application.allocation_revision_pipeline import (
    run_allocation_decision_reiter_kernel_revision,
    run_allocation_decision_reiter_partial_meet_revision,
)
from timetable_revision.domain.allocation_perturbations import (
    InvalidRoom,
    InvalidTime,
)
from timetable_revision.experiments.allocation_scenarios import (
    AllocationDecisionScenario,
    AllocationDisruptionScenario,
)
from timetable_revision.io.timetable_writer import (
    write_allocation_changes_csv,
    write_allocation_solution_by_professor_csv,
    write_allocation_solution_csv,
)


ExperimentScenario = (
    AllocationDecisionScenario
    | AllocationDisruptionScenario
)


@dataclass(frozen=True)
class AllocationExperimentResult:
    scenario_id: str
    seed: int
    algorithm: str
    perturbation_type: str
    status: str
    runtime_seconds: float

    total_changes: int | None
    normalized_hamming_distance: float | None
    professor_changes: int | None
    time_changes: int | None
    room_changes: int | None
    total_decisions: int | None
    changed_sections: int | None

    perturbation_count: int = 1
    hamming_per_perturbation: float | None = None
    error_message: str | None = None


def _get_revision_function(
    algorithm: str,
):
    if algorithm == "kernel-reiter":
        return (
            run_allocation_decision_reiter_kernel_revision
        )

    if algorithm == "partial-meet-reiter":
        return (
            run_allocation_decision_reiter_partial_meet_revision
        )

    raise ValueError(
        "Algoritmo não suportado: "
        f"{algorithm}"
    )


def _get_scenario_perturbations(
    scenario: ExperimentScenario,
):
    if isinstance(
        scenario,
        AllocationDisruptionScenario,
    ):
        return scenario.perturbations

    return (
        scenario.perturbation,
    )


def _get_perturbation_type(
    scenario: ExperimentScenario,
) -> str:
    if isinstance(
        scenario,
        AllocationDisruptionScenario,
    ):
        return (
            scenario.disruption_type
        )

    perturbation = (
        scenario.perturbation
    )

    if isinstance(
        perturbation,
        InvalidTime,
    ):
        return "invalid_time"

    if isinstance(
        perturbation,
        InvalidRoom,
    ):
        return "invalid_room"

    return type(
        perturbation
    ).__name__


def _safe_directory_name(
    value: str,
) -> str:
    return (
        value
        .strip()
        .replace(" ", "-")
        .replace("/", "-")
        .replace("\\", "-")
    )


def _write_experiment_outputs(
    result,
    output_dir: Path,
    scenario_id: str,
    algorithm: str,
) -> None:
    scenario_directory = (
        output_dir
        / _safe_directory_name(
            scenario_id
        )
        / _safe_directory_name(
            algorithm
        )
    )

    scenario_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    write_allocation_solution_csv(
        result.revised_allocations,
        scenario_directory
        / "solution_revised.csv",
    )

    write_allocation_solution_by_professor_csv(
        result.revised_allocations,
        scenario_directory
        / "solution_by_professor.csv",
    )

    write_allocation_changes_csv(
        result.changes,
        scenario_directory
        / "changes.csv",
    )


def run_allocation_experiment(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
    rooms: pd.DataFrame,
    original_allocations: pd.DataFrame,
    scenario: ExperimentScenario,
    algorithm: str,
    output_dir: str | Path | None = None,
) -> AllocationExperimentResult:
    revision_function = (
        _get_revision_function(
            algorithm
        )
    )

    perturbation_type = (
        _get_perturbation_type(
            scenario
        )
    )

    perturbations = (
        _get_scenario_perturbations(
            scenario
        )
    )

    perturbation_count = len(
        perturbations
    )

    start = perf_counter()

    try:
        result = revision_function(
            sigaa=sigaa,
            preferences=preferences,
            perturbations=(
                perturbations
            ),
            rooms=rooms,
            original_allocations=(
                original_allocations
            ),
        )

        runtime_seconds = (
            perf_counter() - start
        )

        if output_dir is not None:
            _write_experiment_outputs(
                result=result,
                output_dir=Path(
                    output_dir
                ),
                scenario_id=(
                    scenario.scenario_id
                ),
                algorithm=algorithm,
            )

        distance = (
            result.hamming_distance
        )

        if perturbation_count > 0:
            hamming_per_perturbation = (
                distance.total
                / perturbation_count
            )
        else:
            hamming_per_perturbation = None

        return AllocationExperimentResult(
            scenario_id=(
                scenario.scenario_id
            ),
            seed=scenario.seed,
            algorithm=algorithm,
            perturbation_type=(
                perturbation_type
            ),
            status="solved",
            runtime_seconds=(
                runtime_seconds
            ),
            total_changes=(
                distance.total
            ),
            normalized_hamming_distance=(
                distance.normalized
            ),
            professor_changes=(
                distance.professor_changes
            ),
            time_changes=(
                distance.time_changes
            ),
            room_changes=(
                distance.room_changes
            ),
            total_decisions=(
                distance.total_decisions
            ),
            changed_sections=len(
                result.changes
            ),
            perturbation_count=(
                perturbation_count
            ),
            hamming_per_perturbation=(
                hamming_per_perturbation
            ),
            error_message=None,
        )

    except Exception as error:
        runtime_seconds = (
            perf_counter() - start
        )

        return AllocationExperimentResult(
            scenario_id=(
                scenario.scenario_id
            ),
            seed=scenario.seed,
            algorithm=algorithm,
            perturbation_type=(
                perturbation_type
            ),
            status="error",
            runtime_seconds=(
                runtime_seconds
            ),
            total_changes=None,
            normalized_hamming_distance=None,
            professor_changes=None,
            time_changes=None,
            room_changes=None,
            total_decisions=None,
            changed_sections=None,
            perturbation_count=(
                perturbation_count
            ),
            hamming_per_perturbation=None,
            error_message=(
                f"{type(error).__name__}: "
                f"{error}"
            ),
        )


def write_experiment_summary_csv(
    results: tuple[
        AllocationExperimentResult,
        ...,
    ],
    path: str | Path,
) -> None:
    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    rows = [
        asdict(result)
        for result in results
    ]

    dataframe = pd.DataFrame(
        rows
    )

    columns = [
        "scenario_id",
        "seed",
        "algorithm",
        "perturbation_type",
        "perturbation_count",
        "status",
        "runtime_seconds",
        "total_changes",
        "normalized_hamming_distance",
        "hamming_per_perturbation",
        "professor_changes",
        "time_changes",
        "room_changes",
        "total_decisions",
        "changed_sections",
        "error_message",
    ]

    if dataframe.empty:
        dataframe = pd.DataFrame(
            columns=columns
        )
    else:
        dataframe = dataframe[
            columns
        ]

    dataframe.to_csv(
        path,
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )


def run_allocation_experiment_suite(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
    rooms: pd.DataFrame,
    original_allocations: pd.DataFrame,
    scenarios: tuple[
        ExperimentScenario,
        ...,
    ],
    output_dir: str | Path,
    algorithms: tuple[
        str,
        ...,
    ] = (
        "kernel-reiter",
        "partial-meet-reiter",
    ),
) -> tuple[
    AllocationExperimentResult,
    ...,
]:
    output_dir = Path(
        output_dir
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    results = []

    for scenario in scenarios:
        for algorithm in algorithms:
            result = (
                run_allocation_experiment(
                    sigaa=sigaa,
                    preferences=preferences,
                    rooms=rooms,
                    original_allocations=(
                        original_allocations
                    ),
                    scenario=scenario,
                    algorithm=algorithm,
                    output_dir=(
                        output_dir
                    ),
                )
            )

            results.append(
                result
            )

    results_tuple = tuple(
        results
    )

    write_experiment_summary_csv(
        results_tuple,
        output_dir
        / "summary.csv",
    )

    return results_tuple