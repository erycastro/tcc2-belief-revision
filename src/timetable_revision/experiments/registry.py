"""Registro das seis configuracoes experimentais."""

from timetable_revision.application.allocation_revision_pipeline import (
    run_allocation_decision_reiter_kernel_revision,
    run_allocation_decision_reiter_partial_meet_revision,
    run_allocation_decision_maxsat_revision,
    run_allocation_decision_maxsat_lex_revision,
)
from timetable_revision.application.allocation_reiter_lex_pipeline import (
    run_allocation_decision_reiter_kernel_lex_revision,
    run_allocation_decision_reiter_partial_meet_lex_revision,
)


INPUT_FILES = (
    "input_sigaa.csv",
    "input_preferences.csv",
    "input_rooms.csv",
    "input_allocations.csv",
    "scenarios.csv",
)


VARIANTS = {
    "kernel-reiter": (
        "kernel",
        "A",
        run_allocation_decision_reiter_kernel_revision,
    ),
    "kernel-reiter-lex": (
        "kernel",
        "B",
        run_allocation_decision_reiter_kernel_lex_revision,
    ),
    "partial-meet-reiter": (
        "partial-meet",
        "A",
        run_allocation_decision_reiter_partial_meet_revision,
    ),
    "partial-meet-reiter-lex": (
        "partial-meet",
        "B",
        run_allocation_decision_reiter_partial_meet_lex_revision,
    ),
    "maxsat-rc2": (
        "maxsat",
        "A",
        run_allocation_decision_maxsat_revision,
    ),
    "maxsat-rc2-lex": (
        "maxsat",
        "B",
        run_allocation_decision_maxsat_lex_revision,
    ),
}


PAIRS = (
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
