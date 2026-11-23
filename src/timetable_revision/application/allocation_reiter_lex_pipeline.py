
"""Integracao dos operadores Reiter lexicograficos ao pipeline.

As duas variantes otimizam, nesta ordem:

1. Distancia de Hamming (numero de crencas relaxadas).
2. Quantidade de crencas temporais relaxadas.

Reutiliza a construcao das restricoes, decodificacao
e metricas do pipeline original.

Nao modifica os operadores tradicionais.
"""

import pandas as pd

from timetable_revision.application.allocation_revision_pipeline import (
    AllocationDecisionRevisionPipelineResult,
    run_allocation_decision_revision,
)
from timetable_revision.domain.allocation_perturbations import (
    AllocationDecisionPerturbation,
)
from timetable_revision.revision.kernel_reiter_lex import (
    ReiterKernelLexRevision,
)
from timetable_revision.revision.partial_meet_reiter_lex import (
    ReiterPartialMeetLexRevision,
)
from timetable_revision.sat.pysat_oracle import PySATOracle


def run_allocation_decision_reiter_kernel_lex_revision(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
    perturbations: tuple[
        AllocationDecisionPerturbation, ...
    ],
    rooms: pd.DataFrame | None = None,
    original_allocations: pd.DataFrame | None = None,
    max_shift_minutes: int | None = None,
) -> AllocationDecisionRevisionPipelineResult:
    """Executa Kernel Reiter com incisao lexicografica.

    Utiliza a mesma formulacao do pipeline original,
    substituindo apenas a politica de escolha da incisao.

    Prioridades:
        1. Minimo numero de crencas removidas.
        2. Minimo numero de crencas temporais removidas.
    """

    operator = ReiterKernelLexRevision(
        PySATOracle()
    )

    return run_allocation_decision_revision(
        sigaa=sigaa,
        preferences=preferences,
        perturbations=perturbations,
        operator=operator,
        rooms=rooms,
        original_allocations=original_allocations,
        max_shift_minutes=max_shift_minutes,
    )


def run_allocation_decision_reiter_partial_meet_lex_revision(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
    perturbations: tuple[
        AllocationDecisionPerturbation, ...
    ],
    rooms: pd.DataFrame | None = None,
    original_allocations: pd.DataFrame | None = None,
    max_shift_minutes: int | None = None,
) -> AllocationDecisionRevisionPipelineResult:
    """Executa Partial Meet Reiter com selecao lexicografica.

    Utiliza a mesma formulacao do pipeline original,
    substituindo apenas a politica de escolha do remainder.

    Prioridades:
        1. Maximo numero de crencas preservadas.
        2. Maximo numero de crencas temporais preservadas.
    """

    operator = ReiterPartialMeetLexRevision(
        PySATOracle()
    )

    return run_allocation_decision_revision(
        sigaa=sigaa,
        preferences=preferences,
        perturbations=perturbations,
        operator=operator,
        rooms=rooms,
        original_allocations=original_allocations,
        max_shift_minutes=max_shift_minutes,
    )
