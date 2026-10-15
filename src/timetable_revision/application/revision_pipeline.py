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
from timetable_revision.revision.operator import (
    RevisionOperator,
)
from timetable_revision.revision.partial_meet import (
    ExactPartialMeetRevision,
)


@dataclass(frozen=True)
class RevisionPipelineResult:
    revised_solution: TimetableSolution
    changes: tuple[AssignmentChange, ...]

def run_revision(
    scenario: RevisionScenario,
    operator: RevisionOperator,
) -> RevisionPipelineResult:
    variable_map = VariableMap(
        scenario.instance
    )

    hard_clauses = HardConstraintEncoder(
        scenario.instance,
        variable_map,
    ).encode()

    belief_base = BeliefBase.from_solution(
        scenario.original_solution
    )

    belief_encoder = BeliefEncoder(
        belief_base,
        variable_map,
    )

    belief_clauses = belief_encoder.encode()

    perturbation_encoder = PerturbationEncoder(
        scenario.instance,
        variable_map,
    )

    perturbation_clauses = []

    for perturbation in scenario.perturbations:
        perturbation_clauses.extend(
            perturbation_encoder.encode(
                perturbation
            )
        )

    clauses = (
        hard_clauses
        + belief_clauses
        + perturbation_clauses
    )

    result = operator.revise(
        clauses,
        belief_encoder,
    )

    decoder = TimetableDecoder(
        variable_map
    )

    revised_solution = decoder.decode(
        result.model
    )

    changes = compare_solutions(
        scenario.original_solution,
        revised_solution,
    )

    return RevisionPipelineResult(
        revised_solution=revised_solution,
        changes=changes,
    )

def run_kernel_revision(
    scenario: RevisionScenario,
) -> RevisionPipelineResult:
    operator = ExactKernelRevision(
        PySATOracle()
    )

    return run_revision(
        scenario,
        operator,
    )

def run_partial_meet_revision(
    scenario: RevisionScenario,
) -> RevisionPipelineResult:
    operator = ExactPartialMeetRevision(
        PySATOracle()
    )

    return run_revision(
        scenario,
        operator,
    )