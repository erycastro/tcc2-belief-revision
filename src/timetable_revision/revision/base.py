from collections.abc import Sequence

from typing import Protocol


class SelectorEncoder(Protocol):
    """Interface de acesso as crencas por seletores SAT."""

    @property
    def assumptions(self) -> tuple[int, ...]:
        ...

    def belief_for_selector(
        self,
        selector: int,
    ) -> object:
        ...


class UnrevisableBeliefBaseError(RuntimeError):
    """
    Indica que as restrições protegidas já são inconsistentes.

    Nesse caso, remover crenças da base não é suficiente
    para tornar o problema satisfatível.
    """


def selectors_to_beliefs(
    selectors: Sequence[int],
    belief_encoder: SelectorEncoder,
) -> tuple[object, ...]:
    """Converte variáveis seletoras SAT em crenças do domínio."""

    return tuple(
        belief_encoder.belief_for_selector(selector)
        for selector in selectors
    )
