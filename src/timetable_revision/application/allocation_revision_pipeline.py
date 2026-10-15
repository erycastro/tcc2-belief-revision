from dataclasses import dataclass

import pandas as pd

from timetable_revision.application.allocation_validation import (
    validate_allocation_inputs,
    validate_candidate_coverage,
)
from timetable_revision.comparison.allocation_diff import (
    compare_allocation_sigaa,
)
from timetable_revision.domain.allocation_beliefs import (
    AllocationBeliefBase,
)
from timetable_revision.domain.allocation_changes import (
    AllocationChange,
)
from timetable_revision.domain.allocation_perturbations import (
    AllocationPerturbation,
)
from timetable_revision.encoding.allocation_beliefs import (
    AllocationBeliefEncoder,
)
from timetable_revision.encoding.allocation_constraints import (
    AllocationHardConstraintEncoder,
)
from timetable_revision.encoding.allocation_decoder import (
    AllocationDecoder,
)
from timetable_revision.encoding.allocation_perturbations import (
    AllocationPerturbationEncoder,
)
from timetable_revision.encoding.allocation_variables import (
    AllocationVariableMap,
)
from timetable_revision.io.sigaa_dataframe import (
    build_allocation_candidates,
    collapse_allocations_to_sigaa,
    explode_sigaa_allocations,
)
from timetable_revision.revision.kernel import (
    ExactKernelRevision,
)
from timetable_revision.revision.operator import (
    RevisionOperator,
)
from timetable_revision.revision.partial_meet import (
    ExactPartialMeetRevision,
)
from timetable_revision.sat.pysat_oracle import (
    PySATOracle,
)
from timetable_revision.revision.kernel_reiter import (
    ReiterKernelRevision,
)
from timetable_revision.revision.partial_meet_reiter import (
    ReiterPartialMeetRevision,
)


@dataclass(frozen=True)
class AllocationRevisionPipelineResult:
    revised_sigaa: pd.DataFrame
    revised_allocations: pd.DataFrame
    changes: tuple[AllocationChange, ...]


def run_allocation_revision(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
    perturbations: tuple[
        AllocationPerturbation,
        ...,
    ],
    operator: RevisionOperator,
) -> AllocationRevisionPipelineResult:
    # Valida a relação entre a alocação atual
    # e a tabela de elegibilidade/preferências.
    validate_allocation_inputs(
        sigaa,
        preferences,
    )

    # Transforma cada turma em uma linha por
    # encontro/horário.
    allocations = explode_sigaa_allocations(
        sigaa
    )

    # Gera todos os candidatos possíveis para
    # cada encontro a partir da tabela de
    # preferências/elegibilidade.
    candidates = build_allocation_candidates(
        allocations,
        preferences,
    )

    # Garante que o merge não eliminou
    # silenciosamente nenhum encontro.
    validate_candidate_coverage(
        allocations,
        candidates,
    )

    # Cria uma variável proposicional para cada
    # combinação:
    #
    # disciplina + turma + horário + docente
    variable_map = AllocationVariableMap(
        candidates
    )

    # Restrições duras do problema:
    #
    # - exatamente um docente por encontro;
    # - mesmo docente em todos os encontros
    #   da mesma turma;
    # - um docente não pode ministrar duas
    #   turmas no mesmo horário.
    hard_clauses = (
        AllocationHardConstraintEncoder(
            candidates,
            variable_map,
        ).encode()
    )

    # A alocação original do SIGAA é transformada
    # na base de crenças revisável.
    belief_base = (
        AllocationBeliefBase.from_allocations(
            allocations
        )
    )

    # Cada crença recebe uma variável seletora.
    belief_encoder = AllocationBeliefEncoder(
        belief_base,
        variable_map,
    )

    belief_clauses = (
        belief_encoder.encode()
    )

    # As novas informações são protegidas:
    # elas não podem ser removidas pelo operador
    # de revisão.
    perturbation_encoder = (
        AllocationPerturbationEncoder(
            variable_map
        )
    )

    perturbation_clauses: list[
        list[int]
    ] = []

    for perturbation in perturbations:
        perturbation_clauses.extend(
            perturbation_encoder.encode(
                perturbation
            )
        )

    # Fórmula proposicional completa.
    clauses = (
        hard_clauses
        + belief_clauses
        + perturbation_clauses
    )

    # O operador decide quais crenças originais
    # precisam ser abandonadas para restaurar
    # a consistência.
    revision_result = operator.revise(
        clauses,
        belief_encoder,
    )

    # Converte o modelo SAT novamente para
    # alocações compreensíveis no domínio.
    decoder = AllocationDecoder(
        variable_map,
        candidates,
    )

    revised_allocations = decoder.decode(
        revision_result.model
    )

    # Reconstrói o formato simplificado do SIGAA:
    #
    # disciplina;turma;docente;horarios;
    # matriculados;capacidade
    revised_sigaa = (
        collapse_allocations_to_sigaa(
            revised_allocations
        )
    )

    # Compara a alocação original e a revisada
    # em nível de turma.
    changes = compare_allocation_sigaa(
        sigaa,
        revised_sigaa,
    )

    return AllocationRevisionPipelineResult(
        revised_sigaa=revised_sigaa,
        revised_allocations=(
            revised_allocations
        ),
        changes=changes,
    )


def run_allocation_kernel_revision(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
    perturbations: tuple[
        AllocationPerturbation,
        ...,
    ],
) -> AllocationRevisionPipelineResult:
    return run_allocation_revision(
        sigaa=sigaa,
        preferences=preferences,
        perturbations=perturbations,
        operator=ExactKernelRevision(
            PySATOracle()
        ),
    )


def run_allocation_partial_meet_revision(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
    perturbations: tuple[
        AllocationPerturbation,
        ...,
    ],
) -> AllocationRevisionPipelineResult:
    return run_allocation_revision(
        sigaa=sigaa,
        preferences=preferences,
        perturbations=perturbations,
        operator=ExactPartialMeetRevision(
            PySATOracle()
        ),
    )

def run_allocation_reiter_kernel_revision(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
    perturbations: tuple[
        AllocationPerturbation,
        ...,
    ],
) -> AllocationRevisionPipelineResult:
    return run_allocation_revision(
        sigaa=sigaa,
        preferences=preferences,
        perturbations=perturbations,
        operator=ReiterKernelRevision(
            PySATOracle()
        ),
    )

def run_allocation_reiter_partial_meet_revision(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
    perturbations: tuple[
        AllocationPerturbation,
        ...,
    ],
) -> AllocationRevisionPipelineResult:
    return run_allocation_revision(
        sigaa=sigaa,
        preferences=preferences,
        perturbations=perturbations,
        operator=ReiterPartialMeetRevision(
            PySATOracle()
        ),
    )