
"""Revisao por MaxSAT com minimizacao exata de mudancas.

Implementa o primeiro objetivo da estrategia de Lemos:
preservar o maior numero possivel de decisoes originais.

Nao implementa ainda o objetivo secundario de qualidade.
"""

from dataclasses import dataclass

from pysat.examples.rc2 import RC2
from pysat.formula import WCNF

from timetable_revision.revision.base import (
    UnrevisableBeliefBaseError,
)


@dataclass(frozen=True)
class MaxSATRevisionResult:
    model: tuple[int, ...]
    optimal_cost: int
    retained_selectors: tuple[int, ...]
    relaxed_selectors: tuple[int, ...]


class RC2MaxSATRevision:
    """Encontra uma solucao com minimo de crencas relaxadas."""

    def revise(
        self,
        clauses: list[list[int]],
        belief_encoder,
    ) -> MaxSATRevisionResult:

        selectors = tuple(belief_encoder.assumptions)

        if len(selectors) != len(set(selectors)):
            raise ValueError(
                "Existem seletores de crencas duplicados."
            )

        if any(selector <= 0 for selector in selectors):
            raise ValueError(
                "Os seletores devem ser inteiros positivos."
            )

        formula = WCNF()

        # As restricoes do problema sao obrigatorias.
        # Incluem restricoes de alocacao, perturbacoes
        # e implicacoes entre seletores e decisoes.
        for clause in clauses:
            formula.append(list(clause))

        # Cada decisao original recebe peso 1.
        # Relaxar uma decisao custa uma unidade.
        for selector in selectors:
            formula.append([selector], weight=1)

        # RC2 resolve o problema MaxSAT.
        with RC2(formula) as solver:
            model = solver.compute()

            if model is None:
                raise UnrevisableBeliefBaseError(
                    "As restricoes duras sao inconsistentes. "
                    "Relaxar crencas nao resolve o problema."
                )

            optimal_cost = int(solver.cost)

        positive_literals = {
            literal
            for literal in model
            if literal > 0
        }

        retained = tuple(
            selector
            for selector in selectors
            if selector in positive_literals
        )

        relaxed = tuple(
            selector
            for selector in selectors
            if selector not in positive_literals
        )

        if len(relaxed) != optimal_cost:
            raise RuntimeError(
                "O custo MaxSAT nao corresponde ao "
                "numero de seletores relaxados."
            )

        return MaxSATRevisionResult(
            model=tuple(model),
            optimal_cost=optimal_cost,
            retained_selectors=retained,
            relaxed_selectors=relaxed,
        )
