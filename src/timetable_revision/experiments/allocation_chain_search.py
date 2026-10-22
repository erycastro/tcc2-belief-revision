from dataclasses import dataclass

import pandas as pd

from timetable_revision.application.allocation_revision_pipeline import (
    run_allocation_decision_reiter_kernel_revision,
    run_allocation_decision_reiter_partial_meet_revision,
)
from timetable_revision.domain.allocation_changes import (
    AllocationChange,
)
from timetable_revision.domain.allocation_perturbations import (
    InvalidRoom,
    InvalidTime,
)
from timetable_revision.experiments.allocation_scenarios import (
    AllocationDecisionScenario,
)


@dataclass(frozen=True)
class ChainScenarioResult:
    scenario_id: str
    algorithm: str
    perturbation_type: str

    total_changes: int
    professor_changes: int
    time_changes: int
    room_changes: int

    changed_sections: int

    changes: tuple[
        AllocationChange,
        ...,
    ]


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


def _get_perturbation_type(
    scenario: AllocationDecisionScenario,
) -> str:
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


def find_chain_scenarios(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
    rooms: pd.DataFrame,
    original_allocations: pd.DataFrame,
    scenarios: tuple[
        AllocationDecisionScenario,
        ...,
    ],
    algorithm: str = "kernel-reiter",
    min_total_changes: int = 2,
) -> tuple[
    ChainScenarioResult,
    ...,
]:
    """
    Executa os cenários individualmente e
    retorna apenas aqueles que provocam uma
    cadeia de alterações.

    Por padrão, consideramos cadeia qualquer
    cenário com Hamming Distance total >= 2.
    """

    if min_total_changes < 2:
        raise ValueError(
            "Uma cadeia deve possuir pelo menos "
            "2 decisões alteradas."
        )

    revision_function = (
        _get_revision_function(
            algorithm
        )
    )

    chain_results = []

    for scenario in scenarios:
        result = revision_function(
            sigaa=sigaa,
            preferences=preferences,
            perturbations=(
                scenario.perturbation,
            ),
            rooms=rooms,
            original_allocations=(
                original_allocations
            ),
        )

        distance = (
            result.hamming_distance
        )

        if (
            distance.total
            < min_total_changes
        ):
            continue

        chain_results.append(
            ChainScenarioResult(
                scenario_id=(
                    scenario.scenario_id
                ),
                algorithm=algorithm,
                perturbation_type=(
                    _get_perturbation_type(
                        scenario
                    )
                ),
                total_changes=(
                    distance.total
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
                changed_sections=len(
                    result.changes
                ),
                changes=(
                    result.changes
                ),
            )
        )

    chain_results.sort(
        key=lambda result: (
            -result.total_changes,
            result.scenario_id,
        )
    )

    return tuple(
        chain_results
    )