import multiprocessing
from dataclasses import dataclass
from pathlib import Path
from queue import Empty
from time import perf_counter

from timetable_revision.application.allocation_revision_pipeline import (
    run_allocation_kernel_revision,
    run_allocation_partial_meet_revision,
    run_allocation_reiter_kernel_revision,
    run_allocation_reiter_partial_meet_revision,
)
from timetable_revision.domain.allocation_beliefs import (
    AllocationBeliefBase,
)
from timetable_revision.encoding.allocation_beliefs import (
    AllocationBeliefEncoder,
)
from timetable_revision.encoding.allocation_constraints import (
    AllocationHardConstraintEncoder,
)
from timetable_revision.encoding.allocation_perturbations import (
    AllocationPerturbationEncoder,
)
from timetable_revision.encoding.allocation_variables import (
    AllocationVariableMap,
)
from timetable_revision.io.allocation_perturbation_loader import (
    load_allocation_perturbations,
)
from timetable_revision.io.professor_preferences_loader import (
    load_professor_preferences,
)
from timetable_revision.io.sigaa_dataframe import (
    build_allocation_candidates,
    explode_sigaa_allocations,
    load_sigaa_dataframe,
)


@dataclass(frozen=True)
class ExperimentResult:
    algorithm: str
    status: str

    runtime_seconds: float

    sections: int
    beliefs: int
    candidate_atoms: int
    perturbations: int

    hard_clauses: int
    belief_clauses: int
    perturbation_clauses: int
    total_clauses: int
    sat_variables: int

    section_changes: int | None
    belief_changes: int | None


def count_belief_changes(
    original_allocations,
    revised_allocations,
) -> int:
    """
    Conta quantas crenças da alocação original
    deixaram de estar presentes na solução revisada.

    Neste momento, esta métrica representa
    crenças originais abandonadas, e não a
    diferença simétrica completa entre soluções.
    """

    original = {
        (
            row.disciplina,
            row.turma,
            row.horario,
            row.docente_atual,
        )
        for row in original_allocations.itertuples(
            index=False
        )
    }

    revised = {
        (
            row.disciplina,
            row.turma,
            row.horario,
            row.docente,
        )
        for row in revised_allocations.itertuples(
            index=False
        )
    }

    return len(
        original - revised
    )


def _count_sat_variables(
    clauses: list[list[int]],
) -> int:
    """
    Conta as variáveis proposicionais que aparecem
    efetivamente na fórmula CNF.

    Como as variáveis SAT são representadas por
    inteiros positivos e suas negações por inteiros
    negativos, ignoramos o sinal de cada literal.
    """

    variables = {
        abs(literal)
        for clause in clauses
        for literal in clause
    }

    return len(variables)


def _load_experiment_metadata(
    data_dir: str | Path,
) -> dict:
    """
    Carrega a instância e calcula métricas
    estruturais da codificação proposicional.

    Esta função não executa nenhum operador
    de revisão.
    """

    data_dir = Path(data_dir)

    sigaa = load_sigaa_dataframe(
        data_dir / "turmas.csv"
    )

    preferences = (
        load_professor_preferences(
            data_dir / "preferencias.csv"
        )
    )

    perturbations = (
        load_allocation_perturbations(
            data_dir
            / "perturbacoes_alocacao.csv"
        )
    )

    allocations = explode_sigaa_allocations(
        sigaa
    )

    candidates = build_allocation_candidates(
        allocations,
        preferences,
    )

    variable_map = AllocationVariableMap(
        candidates
    )

    hard_clauses = (
        AllocationHardConstraintEncoder(
            candidates,
            variable_map,
        ).encode()
    )

    belief_base = (
        AllocationBeliefBase.from_allocations(
            allocations
        )
    )

    belief_encoder = AllocationBeliefEncoder(
        belief_base,
        variable_map,
    )

    belief_clauses = (
        belief_encoder.encode()
    )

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

    all_clauses = (
        hard_clauses
        + belief_clauses
        + perturbation_clauses
    )

    return {
        "sections": len(sigaa),
        "beliefs": len(
            belief_base.beliefs
        ),
        "candidate_atoms": len(
            variable_map
        ),
        "perturbations": len(
            perturbations
        ),
        "hard_clauses": len(
            hard_clauses
        ),
        "belief_clauses": len(
            belief_clauses
        ),
        "perturbation_clauses": len(
            perturbation_clauses
        ),
        "total_clauses": len(
            all_clauses
        ),
        "sat_variables": (
            _count_sat_variables(
                all_clauses
            )
        ),
    }


def run_experiment(
    data_dir: str | Path,
    algorithm: str,
) -> ExperimentResult:
    data_dir = Path(data_dir)

    metadata = _load_experiment_metadata(
        data_dir
    )

    sigaa = load_sigaa_dataframe(
        data_dir / "turmas.csv"
    )

    preferences = (
        load_professor_preferences(
            data_dir / "preferencias.csv"
        )
    )

    perturbations = (
        load_allocation_perturbations(
            data_dir
            / "perturbacoes_alocacao.csv"
        )
    )

    allocations = explode_sigaa_allocations(
        sigaa
    )

    if algorithm == "kernel":
        revision_function = (
            run_allocation_kernel_revision
        )

    elif algorithm == "kernel-reiter":
        revision_function = (
            run_allocation_reiter_kernel_revision
        )

    elif algorithm == "partial-meet":
        revision_function = (
            run_allocation_partial_meet_revision
        )
    elif algorithm == "partial-meet-reiter":
        revision_function = (
            run_allocation_reiter_partial_meet_revision
        )
    else:
        raise ValueError(
            f"Algoritmo não suportado: {algorithm}"
        )

    start = perf_counter()

    result = revision_function(
        sigaa,
        preferences,
        perturbations,
    )

    runtime_seconds = (
        perf_counter() - start
    )

    belief_changes = count_belief_changes(
        allocations,
        result.revised_allocations,
    )

    return ExperimentResult(
        algorithm=algorithm,
        status="solved",
        runtime_seconds=runtime_seconds,
        sections=metadata[
            "sections"
        ],
        beliefs=metadata[
            "beliefs"
        ],
        candidate_atoms=metadata[
            "candidate_atoms"
        ],
        perturbations=metadata[
            "perturbations"
        ],
        hard_clauses=metadata[
            "hard_clauses"
        ],
        belief_clauses=metadata[
            "belief_clauses"
        ],
        perturbation_clauses=metadata[
            "perturbation_clauses"
        ],
        total_clauses=metadata[
            "total_clauses"
        ],
        sat_variables=metadata[
            "sat_variables"
        ],
        section_changes=len(
            result.changes
        ),
        belief_changes=belief_changes,
    )


def _experiment_worker(
    data_dir: str,
    algorithm: str,
    result_queue,
) -> None:
    try:
        result = run_experiment(
            data_dir,
            algorithm,
        )

        result_queue.put(
            (
                "success",
                result,
            )
        )

    except Exception as error:
        result_queue.put(
            (
                "error",
                type(error).__name__,
                str(error),
            )
        )


def _build_unsolved_result(
    algorithm: str,
    status: str,
    runtime_seconds: float,
    metadata: dict,
) -> ExperimentResult:
    return ExperimentResult(
        algorithm=algorithm,
        status=status,
        runtime_seconds=runtime_seconds,
        sections=metadata[
            "sections"
        ],
        beliefs=metadata[
            "beliefs"
        ],
        candidate_atoms=metadata[
            "candidate_atoms"
        ],
        perturbations=metadata[
            "perturbations"
        ],
        hard_clauses=metadata[
            "hard_clauses"
        ],
        belief_clauses=metadata[
            "belief_clauses"
        ],
        perturbation_clauses=metadata[
            "perturbation_clauses"
        ],
        total_clauses=metadata[
            "total_clauses"
        ],
        sat_variables=metadata[
            "sat_variables"
        ],
        section_changes=None,
        belief_changes=None,
    )


def run_experiment_with_timeout(
    data_dir: str | Path,
    algorithm: str,
    timeout_seconds: float,
) -> ExperimentResult:
    if timeout_seconds <= 0:
        raise ValueError(
            "timeout_seconds deve ser maior que zero."
        )

    if algorithm not in {
        "kernel",
        "kernel-reiter",
        "partial-meet",
        "partial-meet-reiter",
    }:
        raise ValueError(
            f"Algoritmo não suportado: {algorithm}"
        )

    metadata = _load_experiment_metadata(
        data_dir
    )

    context = (
        multiprocessing.get_context(
            "spawn"
        )
    )

    result_queue = context.Queue()

    process = context.Process(
        target=_experiment_worker,
        args=(
            str(data_dir),
            algorithm,
            result_queue,
        ),
    )

    process.start()

    process.join(
        timeout_seconds
    )

    if process.is_alive():
        process.terminate()
        process.join()

        result_queue.close()
        result_queue.join_thread()

        return _build_unsolved_result(
            algorithm=algorithm,
            status="timeout",
            runtime_seconds=(
                timeout_seconds
            ),
            metadata=metadata,
        )

    try:
        message = (
            result_queue.get_nowait()
        )

    except Empty:
        result_queue.close()
        result_queue.join_thread()

        return _build_unsolved_result(
            algorithm=algorithm,
            status="error",
            runtime_seconds=0.0,
            metadata=metadata,
        )

    result_queue.close()
    result_queue.join_thread()

    if message[0] == "error":
        return _build_unsolved_result(
            algorithm=algorithm,
            status="error",
            runtime_seconds=0.0,
            metadata=metadata,
        )

    return message[1]