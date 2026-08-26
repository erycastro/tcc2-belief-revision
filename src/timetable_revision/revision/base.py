from collections.abc import Sequence

from timetable_revision.domain.beliefs import Belief
from timetable_revision.encoding.beliefs import BeliefEncoder


class UnrevisableBeliefBaseError(RuntimeError):
    """
    Indica que as restrições protegidas já são inconsistentes.

    Nesse caso, remover crenças da base não é suficiente
    para tornar o problema satisfatível.
    """


def selectors_to_beliefs(
    selectors: Sequence[int],
    belief_encoder: BeliefEncoder,
) -> tuple[Belief, ...]:
    """Converte variáveis seletoras SAT em crenças do domínio."""

    return tuple(
        belief_encoder.belief_for_selector(selector)
        for selector in selectors
    )