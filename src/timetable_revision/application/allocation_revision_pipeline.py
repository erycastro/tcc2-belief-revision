
from dataclasses import dataclass

import pandas as pd

from timetable_revision.application.allocation_validation import (
    validate_allocation_inputs,
    validate_candidate_coverage,
)
from timetable_revision.comparison.allocation_diff import (
    compare_allocation_sigaa,
)
from timetable_revision.comparison.hamming_distance import (
    HammingDistanceResult,
    semantic_hamming_distance,
)
from timetable_revision.domain.allocation_beliefs import (
    AllocationBeliefBase,
    AllocationDecisionBeliefBase,
    TimeAllocationBelief,
)
from timetable_revision.domain.allocation_changes import AllocationChange
from timetable_revision.domain.allocation_perturbations import (
    AllocationDecisionPerturbation,
    AllocationPerturbation,
)
from timetable_revision.encoding.allocation_beliefs import (
    AllocationBeliefEncoder,
    AllocationDecisionBeliefEncoder,
)
from timetable_revision.encoding.allocation_constraints import (
    AllocationDecisionHardConstraintEncoder,
    AllocationHardConstraintEncoder,
)
from timetable_revision.encoding.allocation_decoder import (
    AllocationDecisionDecoder,
    AllocationDecoder,
)
from timetable_revision.encoding.allocation_perturbations import (
    AllocationDecisionPerturbationEncoder,
    AllocationPerturbationEncoder,
)
from timetable_revision.encoding.allocation_variables import (
    AllocationDecisionVariableMap,
    AllocationVariableMap,
)
from timetable_revision.io.sigaa_dataframe import (
    add_meeting_indices,
    build_allocation_candidates,
    build_professor_decision_candidates,
    build_room_decision_candidates,
    build_time_decision_candidates,
    collapse_allocations_to_sigaa,
    explode_sigaa_allocations,
)
from timetable_revision.io.time_window import (
    filter_time_candidates_by_window,
)
from timetable_revision.revision.kernel import ExactKernelRevision
from timetable_revision.revision.kernel_reiter import ReiterKernelRevision
from timetable_revision.revision.maxsat_rc2 import RC2MaxSATRevision
from timetable_revision.revision.operator import RevisionOperator
from timetable_revision.revision.partial_meet import (
    ExactPartialMeetRevision,
)
from timetable_revision.revision.partial_meet_reiter import (
    ReiterPartialMeetRevision,
)
from timetable_revision.sat.pysat_oracle import PySATOracle


@dataclass(frozen=True)
class AllocationRevisionPipelineResult:
    revised_sigaa: pd.DataFrame
    revised_allocations: pd.DataFrame
    changes: tuple[AllocationChange, ...]


@dataclass(frozen=True)
class AllocationDecisionRevisionPipelineResult:
    revised_sigaa: pd.DataFrame
    revised_allocations: pd.DataFrame
    hamming_distance: HammingDistanceResult
    changes: tuple[AllocationChange, ...] = ()
    maxsat_optimal_cost: int | None = None
    maxsat_secondary_optimal_cost: int | None = None
    maxsat_weighted_cost: int | None = None


# ============================================================
# Pipeline legado de alocacao
# ============================================================

def run_allocation_revision(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
    perturbations: tuple[AllocationPerturbation, ...],
    operator: RevisionOperator,
) -> AllocationRevisionPipelineResult:

    validate_allocation_inputs(sigaa, preferences)

    allocations = explode_sigaa_allocations(sigaa)

    candidates = build_allocation_candidates(
        allocations,
        preferences,
    )

    validate_candidate_coverage(allocations, candidates)

    variable_map = AllocationVariableMap(candidates)

    hard_clauses = AllocationHardConstraintEncoder(
        candidates,
        variable_map,
    ).encode()

    belief_base = AllocationBeliefBase.from_allocations(
        allocations
    )

    belief_encoder = AllocationBeliefEncoder(
        belief_base,
        variable_map,
    )

    belief_clauses = belief_encoder.encode()

    perturbation_encoder = AllocationPerturbationEncoder(
        variable_map
    )

    perturbation_clauses: list[list[int]] = []

    for perturbation in perturbations:
        perturbation_clauses.extend(
            perturbation_encoder.encode(perturbation)
        )

    clauses = (
        hard_clauses
        + belief_clauses
        + perturbation_clauses
    )

    revision_result = operator.revise(
        clauses,
        belief_encoder,
    )

    decoder = AllocationDecoder(
        variable_map,
        candidates,
    )

    revised_allocations = decoder.decode(
        revision_result.model
    )

    revised_sigaa = collapse_allocations_to_sigaa(
        revised_allocations
    )

    changes = compare_allocation_sigaa(
        sigaa,
        revised_sigaa,
    )

    return AllocationRevisionPipelineResult(
        revised_sigaa=revised_sigaa,
        revised_allocations=revised_allocations,
        changes=changes,
    )


def run_allocation_kernel_revision(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
    perturbations: tuple[AllocationPerturbation, ...],
) -> AllocationRevisionPipelineResult:

    return run_allocation_revision(
        sigaa=sigaa,
        preferences=preferences,
        perturbations=perturbations,
        operator=ExactKernelRevision(PySATOracle()),
    )


def run_allocation_partial_meet_revision(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
    perturbations: tuple[AllocationPerturbation, ...],
) -> AllocationRevisionPipelineResult:

    return run_allocation_revision(
        sigaa=sigaa,
        preferences=preferences,
        perturbations=perturbations,
        operator=ExactPartialMeetRevision(PySATOracle()),
    )


def run_allocation_reiter_kernel_revision(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
    perturbations: tuple[AllocationPerturbation, ...],
) -> AllocationRevisionPipelineResult:

    return run_allocation_revision(
        sigaa=sigaa,
        preferences=preferences,
        perturbations=perturbations,
        operator=ReiterKernelRevision(PySATOracle()),
    )


def run_allocation_reiter_partial_meet_revision(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
    perturbations: tuple[AllocationPerturbation, ...],
) -> AllocationRevisionPipelineResult:

    return run_allocation_revision(
        sigaa=sigaa,
        preferences=preferences,
        perturbations=perturbations,
        operator=ReiterPartialMeetRevision(PySATOracle()),
    )


# ============================================================
# Preparacao das alocacoes e salas
# ============================================================

def _prepare_decision_allocations(
    sigaa: pd.DataFrame,
    original_allocations: pd.DataFrame | None,
) -> pd.DataFrame:

    if original_allocations is None:
        allocations = explode_sigaa_allocations(sigaa)
    else:
        allocations = original_allocations.copy()

    if (
        "docente_atual" not in allocations.columns
        and "docente" in allocations.columns
    ):
        allocations = allocations.rename(
            columns={"docente": "docente_atual"}
        )

    required_columns = {
        "disciplina",
        "turma",
        "horario",
        "docente_atual",
        "matriculados",
        "capacidade",
    }

    missing = required_columns - set(allocations.columns)

    if missing:
        raise ValueError(
            "Colunas ausentes nas alocacoes originais: "
            f"{sorted(missing)}"
        )

    if (
        "disciplina_nome" not in allocations.columns
        and "disciplina_nome" in sigaa.columns
    ):
        course_names = sigaa[
            ["disciplina", "turma", "disciplina_nome"]
        ].drop_duplicates()

        allocations = allocations.merge(
            course_names,
            on=["disciplina", "turma"],
            how="left",
            validate="many_to_one",
        )

    if "meeting_index" not in allocations.columns:
        allocations = add_meeting_indices(allocations)

    return allocations


def _validate_room_inputs(
    allocations: pd.DataFrame,
    rooms: pd.DataFrame | None,
) -> bool:

    has_original_rooms = "sala" in allocations.columns
    has_room_domain = rooms is not None

    if has_original_rooms and not has_room_domain:
        raise ValueError(
            "A solucao original possui salas, "
            "mas o dominio de salas nao foi informado."
        )

    if has_room_domain and not has_original_rooms:
        raise ValueError(
            "O dominio de salas foi informado, "
            "mas as alocacoes originais nao possuem "
            "a coluna 'sala'."
        )

    if not has_original_rooms:
        return False

    assert rooms is not None

    if "sala" not in rooms.columns:
        raise ValueError(
            "O dominio de salas deve possuir a coluna 'sala'."
        )

    if allocations["sala"].isna().any():
        raise ValueError(
            "A solucao original possui encontro sem sala."
        )

    original_rooms = {
        str(room).strip()
        for room in allocations["sala"].tolist()
        if str(room).strip()
    }

    available_rooms = {
        str(room).strip()
        for room in rooms["sala"].dropna().tolist()
        if str(room).strip()
    }

    missing_rooms = original_rooms - available_rooms

    if missing_rooms:
        raise ValueError(
            "Salas da solucao original ausentes "
            "do dominio de salas: "
            f"{sorted(missing_rooms)}"
        )

    return True


def _attach_course_names(
    revised_allocations: pd.DataFrame,
    original_allocations: pd.DataFrame,
) -> pd.DataFrame:

    if "disciplina_nome" not in original_allocations.columns:
        return revised_allocations

    if "disciplina_nome" in revised_allocations.columns:
        return revised_allocations

    names = original_allocations[
        ["disciplina", "turma", "disciplina_nome"]
    ].drop_duplicates()

    return revised_allocations.merge(
        names,
        on=["disciplina", "turma"],
        how="left",
        validate="many_to_one",
    )


def _build_original_room_aware_solution(
    allocations: pd.DataFrame,
) -> pd.DataFrame:

    columns = ["disciplina"]

    if "disciplina_nome" in allocations.columns:
        columns.append("disciplina_nome")

    columns.extend([
        "turma",
        "meeting_index",
        "horario",
        "docente_atual",
        "sala",
        "matriculados",
        "capacidade",
    ])

    original = allocations[columns].copy()

    original = original.rename(
        columns={"docente_atual": "docente"}
    )

    return original


# ============================================================
# Pipeline de revisao de decisoes
# ============================================================

def run_allocation_decision_revision(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
    perturbations: tuple[
        AllocationDecisionPerturbation, ...
    ],
    operator: RevisionOperator,
    rooms: pd.DataFrame | None = None,
    original_allocations: pd.DataFrame | None = None,
    max_shift_minutes: int | None = None,
) -> AllocationDecisionRevisionPipelineResult:
    """Executa revisao de decisoes.

    max_shift_minutes=None:
        Mantem o dominio temporal original.

    max_shift_minutes=N:
        Restringe candidatos ao mesmo dia, com mesma
        duracao e deslocamento maximo de N minutos.
    """

    validate_allocation_inputs(sigaa, preferences)

    allocations = _prepare_decision_allocations(
        sigaa,
        original_allocations,
    )

    room_aware = _validate_room_inputs(
        allocations,
        rooms,
    )

    professor_candidates = build_professor_decision_candidates(
        allocations,
        preferences,
    )

    time_candidates = build_time_decision_candidates(
        allocations
    )

    # Filtro aplicado antes da construcao de variaveis
    # e clausulas SAT. Todos os operadores compartilham
    # o mesmo dominio temporal filtrado.
    if max_shift_minutes is not None:
        time_candidates = filter_time_candidates_by_window(
            allocations=allocations,
            time_candidates=time_candidates,
            max_shift_minutes=max_shift_minutes,
        )

    room_candidates = None

    if room_aware:
        assert rooms is not None

        room_candidates = build_room_decision_candidates(
            allocations,
            rooms,
        )

    variable_map = AllocationDecisionVariableMap(
        professor_candidates,
        time_candidates,
        room_candidates,
    )

    hard_clauses = AllocationDecisionHardConstraintEncoder(
        professor_candidates,
        time_candidates,
        variable_map,
        room_candidates,
    ).encode()

    belief_base = (
        AllocationDecisionBeliefBase.from_allocations(
            allocations
        )
    )

    belief_encoder = AllocationDecisionBeliefEncoder(
        belief_base,
        variable_map,
    )

    belief_clauses = belief_encoder.encode()

    perturbation_encoder = (
        AllocationDecisionPerturbationEncoder(variable_map)
    )

    perturbation_clauses: list[list[int]] = []

    for perturbation in perturbations:
        perturbation_clauses.extend(
            perturbation_encoder.encode(perturbation)
        )

    clauses = (
        hard_clauses
        + belief_clauses
        + perturbation_clauses
    )

    revision_result = operator.revise(
        clauses,
        belief_encoder,
    )

    maxsat_optimal_cost = getattr(
        revision_result,
        "optimal_cost",
        None,
    )

    maxsat_secondary_optimal_cost = getattr(
        revision_result,
        "secondary_optimal_cost",
        None,
    )

    maxsat_weighted_cost = getattr(
        revision_result,
        "weighted_cost",
        None,
    )

    decoder = AllocationDecisionDecoder(
        variable_map,
        professor_candidates,
    )

    revised_allocations = decoder.decode(
        revision_result.model
    )

    revised_allocations = _attach_course_names(
        revised_allocations,
        allocations,
    )

    revised_sigaa = collapse_allocations_to_sigaa(
        revised_allocations
    )

    if room_aware:
        original_solution = (
            _build_original_room_aware_solution(
                allocations
            )
        )

        hamming_distance = semantic_hamming_distance(
            original_solution,
            revised_allocations,
        )

        changes = compare_allocation_sigaa(
            original_solution,
            revised_allocations,
        )

    else:
        hamming_distance = semantic_hamming_distance(
            sigaa,
            revised_sigaa,
        )

        changes = compare_allocation_sigaa(
            sigaa,
            revised_sigaa,
        )

    # O custo otimo MaxSAT corresponde a HD semantica
    # nas instancias com salas.
    if (
        room_aware
        and maxsat_optimal_cost is not None
        and maxsat_optimal_cost != hamming_distance.total
    ):
        raise RuntimeError(
            "Custo otimo MaxSAT diferente da HD decodificada: "
            f"custo={maxsat_optimal_cost}, "
            f"HD={hamming_distance.total}."
        )

    return AllocationDecisionRevisionPipelineResult(
        revised_sigaa=revised_sigaa,
        revised_allocations=revised_allocations,
        hamming_distance=hamming_distance,
        changes=changes,
        maxsat_optimal_cost=maxsat_optimal_cost,
        maxsat_secondary_optimal_cost=maxsat_secondary_optimal_cost,
        maxsat_weighted_cost=maxsat_weighted_cost,
    )


# ============================================================
# Adaptador de RC2 lexicografico para crencas de horario
# ============================================================

class _RC2LexicographicTimeRevision(RC2MaxSATRevision):
    """Usa a interface existente do pipeline, sem mudar o RC2 padrao.

    O objetivo secundario incide exclusivamente sobre seletores
    associados a TimeAllocationBelief da solucao inicial.
    """

    def revise(self, clauses, belief_encoder):
        time_selectors = tuple(
            belief_encoder.selector_for(belief)
            for belief in belief_encoder.belief_base.beliefs
            if isinstance(belief, TimeAllocationBelief)
        )

        if not time_selectors:
            raise ValueError(
                "A revisao lexicografica requer crencas de horario."
            )

        return super().revise(
            clauses,
            belief_encoder,
            time_selectors=time_selectors,
        )


# ============================================================
# Funcoes publicas dos operadores
# ============================================================

def run_allocation_decision_reiter_kernel_revision(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
    perturbations: tuple[
        AllocationDecisionPerturbation, ...
    ],
    rooms: pd.DataFrame | None = None,
    original_allocations: pd.DataFrame | None = None,
    max_shift_minutes: int | None = None,
) -> AllocationDecisionRevisionPipelineResult:

    return run_allocation_decision_revision(
        sigaa=sigaa,
        preferences=preferences,
        perturbations=perturbations,
        operator=ReiterKernelRevision(PySATOracle()),
        rooms=rooms,
        original_allocations=original_allocations,
        max_shift_minutes=max_shift_minutes,
    )


def run_allocation_decision_reiter_partial_meet_revision(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
    perturbations: tuple[
        AllocationDecisionPerturbation, ...
    ],
    rooms: pd.DataFrame | None = None,
    original_allocations: pd.DataFrame | None = None,
    max_shift_minutes: int | None = None,
) -> AllocationDecisionRevisionPipelineResult:

    return run_allocation_decision_revision(
        sigaa=sigaa,
        preferences=preferences,
        perturbations=perturbations,
        operator=ReiterPartialMeetRevision(PySATOracle()),
        rooms=rooms,
        original_allocations=original_allocations,
        max_shift_minutes=max_shift_minutes,
    )


def run_allocation_decision_maxsat_revision(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
    perturbations: tuple[
        AllocationDecisionPerturbation, ...
    ],
    rooms: pd.DataFrame | None = None,
    original_allocations: pd.DataFrame | None = None,
    max_shift_minutes: int | None = None,
) -> AllocationDecisionRevisionPipelineResult:
    """Minimiza a HD utilizando RC2.

    Implementa o objetivo primario da adaptacao de Lemos.
    """

    return run_allocation_decision_revision(
        sigaa=sigaa,
        preferences=preferences,
        perturbations=perturbations,
        operator=RC2MaxSATRevision(),
        rooms=rooms,
        original_allocations=original_allocations,
        max_shift_minutes=max_shift_minutes,
    )


def run_allocation_decision_maxsat_lex_revision(
    sigaa: pd.DataFrame,
    preferences: pd.DataFrame,
    perturbations: tuple[
        AllocationDecisionPerturbation, ...
    ],
    rooms: pd.DataFrame | None = None,
    original_allocations: pd.DataFrame | None = None,
    max_shift_minutes: int | None = None,
) -> AllocationDecisionRevisionPipelineResult:
    """Minimiza lexicograficamente (HD, mudancas de horario).

    A segunda componente difere da qualidade geral de Lemos.
    Nao modifica o operador RC2 convencional.
    """

    return run_allocation_decision_revision(
        sigaa=sigaa,
        preferences=preferences,
        perturbations=perturbations,
        operator=_RC2LexicographicTimeRevision(),
        rooms=rooms,
        original_allocations=original_allocations,
        max_shift_minutes=max_shift_minutes,
    )
