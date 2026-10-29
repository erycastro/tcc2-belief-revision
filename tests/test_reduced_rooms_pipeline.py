
"""Valida as grades-base de 13 salas no pipeline completo.

Executa Kernel, Partial Meet e MaxSAT sem perturbacoes.
Cada metodo deve preservar integralmente a grade inicial.
"""

from pathlib import Path

import pandas as pd
import pytest

from timetable_revision.application.allocation_revision_pipeline import (
    run_allocation_decision_maxsat_revision,
    run_allocation_decision_reiter_kernel_revision,
    run_allocation_decision_reiter_partial_meet_revision,
)


BASE_DIR = Path(
    "results/room_reduction_13_candidates"
)

OPERATORS = (
    (
        "kernel-reiter",
        run_allocation_decision_reiter_kernel_revision,
    ),
    (
        "partial-meet-reiter",
        run_allocation_decision_reiter_partial_meet_revision,
    ),
    (
        "maxsat-rc2",
        run_allocation_decision_maxsat_revision,
    ),
)


def load_csv(path: Path) -> pd.DataFrame:
    if not path.is_file():
        raise FileNotFoundError(
            f"Arquivo nao encontrado: {path}"
        )

    return pd.read_csv(
        path,
        sep=";",
        encoding="utf-8-sig",
    )


@pytest.mark.parametrize(
    "candidate",
    ("candidate_01", "candidate_02"),
)
def test_reduced_baseline_is_feasible_for_all_operators(
    candidate,
):
    directory = BASE_DIR / candidate

    sigaa = load_csv(
        directory / "input_sigaa.csv"
    )

    preferences = load_csv(
        directory / "input_preferences.csv"
    )

    rooms = load_csv(
        directory / "input_rooms.csv"
    )

    allocations = load_csv(
        directory / "input_allocations.csv"
    )

    assert len(sigaa) == 108
    assert len(allocations) == 210
    assert len(rooms) == 13

    for algorithm, operator in OPERATORS:
        result = operator(
            sigaa=sigaa,
            preferences=preferences,
            perturbations=(),
            rooms=rooms,
            original_allocations=allocations,
        )

        distance = result.hamming_distance

        message = (
            f"Falha em {candidate}, "
            f"operador {algorithm}"
        )

        assert distance.total == 0, message
        assert distance.professor_changes == 0, message
        assert distance.time_changes == 0, message
        assert distance.room_changes == 0, message

        assert len(result.revised_allocations) == 210
        assert len(result.changes) == 0, message

        revised = result.revised_allocations

        assert set(revised["sala"]) <= set(
            rooms["sala"]
        ), message

        assert not revised.duplicated(
            ["horario", "sala"]
        ).any(), message

        assert not revised.duplicated(
            ["horario", "docente"]
        ).any(), message

        if algorithm == "maxsat-rc2":
            assert result.maxsat_optimal_cost == 0
        else:
            assert result.maxsat_optimal_cost is None
