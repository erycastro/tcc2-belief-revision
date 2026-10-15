from dataclasses import dataclass

from timetable_revision.domain.sigaa import SigaaInput
from timetable_revision.domain.sigaa_beliefs import (
    SigaaBeliefBase,
)
from timetable_revision.domain.sigaa_perturbations import (
    SigaaPerturbation,
)
from timetable_revision.encoding.sigaa_beliefs import (
    SigaaBeliefEncoder,
)
from timetable_revision.encoding.sigaa_constraints import (
    SigaaHardConstraintEncoder,
)
from timetable_revision.encoding.sigaa_decoder import (
    SigaaDecoder,
)
from timetable_revision.encoding.sigaa_perturbations import (
    SigaaPerturbationEncoder,
)
from timetable_revision.encoding.sigaa_variables import (
    SigaaVariableMap,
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
from timetable_revision.comparison.sigaa_diff import (
    compare_sigaa_inputs,
)
from timetable_revision.domain.sigaa_changes import (
    SigaaSectionChange,
)

@dataclass(frozen=True)
class SigaaRevisionPipelineResult:
    revised_input: SigaaInput
    changes: tuple[SigaaSectionChange, ...]


def run_sigaa_revision(
    sigaa_input: SigaaInput,
    perturbations: tuple[SigaaPerturbation, ...],
    operator: RevisionOperator,
) -> SigaaRevisionPipelineResult:
    variable_map = SigaaVariableMap(
        sigaa_input
    )

    hard_clauses = SigaaHardConstraintEncoder(
        sigaa_input,
        variable_map,
    ).encode()

    belief_base = SigaaBeliefBase.from_sigaa_input(
        sigaa_input
    )

    belief_encoder = SigaaBeliefEncoder(
        belief_base,
        variable_map,
    )

    belief_clauses = belief_encoder.encode()

    perturbation_encoder = (
        SigaaPerturbationEncoder(
            variable_map
        )
    )

    perturbation_clauses = []

    for perturbation in perturbations:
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

    revision_result = operator.revise(
        clauses,
        belief_encoder,
    )

    decoder = SigaaDecoder(
        sigaa_input,
        variable_map,
    )

    revised_input = decoder.decode(
        revision_result.model
    )

    changes = compare_sigaa_inputs(
    sigaa_input,
    revised_input,
    )

    return SigaaRevisionPipelineResult(
    revised_input=revised_input,
    changes=changes,
)


def run_sigaa_kernel_revision(
    sigaa_input: SigaaInput,
    perturbations: tuple[SigaaPerturbation, ...],
) -> SigaaRevisionPipelineResult:
    operator = ExactKernelRevision(
        PySATOracle()
    )

    return run_sigaa_revision(
        sigaa_input,
        perturbations,
        operator,
    )


def run_sigaa_partial_meet_revision(
    sigaa_input: SigaaInput,
    perturbations: tuple[SigaaPerturbation, ...],
) -> SigaaRevisionPipelineResult:
    operator = ExactPartialMeetRevision(
        PySATOracle()
    )

    return run_sigaa_revision(
        sigaa_input,
        perturbations,
        operator,
    )