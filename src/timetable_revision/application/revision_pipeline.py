from timetable_revision.comparison.solution_diff import compare_solutions
from timetable_revision.domain.beliefs import BeliefBase
from timetable_revision.domain.changes import AssignmentChange
from timetable_revision.domain.scenario import RevisionScenario
from timetable_revision.encoding.beliefs import BeliefEncoder
from timetable_revision.encoding.constraints import HardConstraintEncoder
from timetable_revision.encoding.decoder import TimetableDecoder
from timetable_revision.encoding.perturbations import PerturbationEncoder
from timetable_revision.encoding.variables import VariableMap
from timetable_revision.revision.kernel import ExactKernelRevision
from timetable_revision.sat.pysat_oracle import PySATOracle
from timetable_revision.domain.solution import TimetableSolution
from dataclasses import dataclass


@dataclass(frozen=True)
class RevisionPipelineResult:
    revised_solution: TimetableSolution
    changes: tuple[AssignmentChange, ...]

def run_kernel_revision(
    scenario: RevisionScenario,
) -> RevisionPipelineResult:

    # 1. Cria uma variável SAT para cada alocação possível.
    variable_map = VariableMap(scenario.instance)

    # 2. Codifica as restrições duras H.
    hard_clauses = HardConstraintEncoder(
        scenario.instance,
        variable_map,
    ).encode()

    # 3. Transforma a grade original em uma base de crenças B.
    belief_base = BeliefBase.from_solution(
        scenario.original_solution
    )

    belief_encoder = BeliefEncoder(
        belief_base,
        variable_map,
    )

    belief_clauses = belief_encoder.encode()

    # 4. Codifica as novas informações alpha.
    perturbation_encoder = PerturbationEncoder(
        scenario.instance,
        variable_map,
    )

    perturbation_clauses = []

    for perturbation in scenario.perturbations:
        perturbation_clauses.extend(
            perturbation_encoder.encode(perturbation)
        )

    # 5. Fórmula completa.
    clauses = (
        hard_clauses
        + belief_clauses
        + perturbation_clauses
    )

    # 6. Executa revisão Kernel.
    oracle = PySATOracle()

    revision = ExactKernelRevision(oracle)

    result = revision.revise(
        clauses,
        belief_encoder,
    )

    # 7. Converte o modelo SAT novamente em uma grade.
    decoder = TimetableDecoder(variable_map)

    revised_solution = decoder.decode(result.model)

    # 8. Produto final: diferença entre antes e depois.
    changes = compare_solutions(
    scenario.original_solution,
    revised_solution,
    )

    return RevisionPipelineResult(
        revised_solution=revised_solution,
        changes=changes,
    )