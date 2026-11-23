
"""Revisao por MaxSAT com objetivos de minima perturbacao.

Modos suportados:
1. HD minima: preserva o maximo de crencas originais.
2. Lexicografico: minimiza HD e, em caso de empate,
   minimiza a quantidade de crencas de horario relaxadas.

A segunda modalidade e uma adaptacao ao dominio estudado,
nao uma reproducao integral da qualidade de Lemos.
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

    # None significa que o objetivo secundario nao foi usado.
    secondary_optimal_cost: int | None = None

    # Custo bruto da formula MaxSAT ponderada.
    weighted_cost: int | None = None


class RC2MaxSATRevision:
    """Revisa crencas por MaxSAT, com HD como prioridade."""

    def revise(
        self,
        clauses: list[list[int]],
        belief_encoder,
        *,
        time_selectors: tuple[int, ...] | None = None,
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

        lexicographic = time_selectors is not None

        if lexicographic:
            time_selectors = tuple(time_selectors)

            if len(time_selectors) != len(set(time_selectors)):
                raise ValueError(
                    "Existem seletores de horario duplicados."
                )

            unknown = set(time_selectors) - set(selectors)

            if unknown:
                raise ValueError(
                    "Seletores de horario desconhecidos: "
                    f"{sorted(unknown)}"
                )

            time_set = set(time_selectors)

            # A prioridade primaria deve superar qualquer
            # variacao possivel no custo secundario.
            primary_weight = len(time_set) + 1

        else:
            time_set = set()
            primary_weight = 1

        formula = WCNF()

        # Todas as restricoes do problema sao obrigatorias.
        for clause in clauses:
            formula.append(list(clause))

        # O modo padrao conserva exatamente os pesos antigos.
        for selector in selectors:
            weight = primary_weight

            if lexicographic and selector in time_set:
                weight += 1

            formula.append([selector], weight=weight)

        with RC2(formula) as solver:
            model = solver.compute()

            if model is None:
                raise UnrevisableBeliefBaseError(
                    "As restricoes duras sao inconsistentes. "
                    "Relaxar crencas nao resolve o problema."
                )

            weighted_cost = int(solver.cost)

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

        # O custo primario permanece sendo a quantidade
        # de decisoes originais nao preservadas.
        optimal_cost = len(relaxed)

        secondary_cost = None

        if lexicographic:
            secondary_cost = sum(
                selector in time_set
                for selector in relaxed
            )

            expected_cost = (
                primary_weight * optimal_cost
                + secondary_cost
            )
        else:
            expected_cost = optimal_cost

        if weighted_cost != expected_cost:
            raise RuntimeError(
                "O custo MaxSAT nao corresponde aos "
                "seletores relaxados e seus pesos."
            )

        return MaxSATRevisionResult(
            model=tuple(model),
            optimal_cost=optimal_cost,
            retained_selectors=retained,
            relaxed_selectors=relaxed,
            secondary_optimal_cost=secondary_cost,
            weighted_cost=weighted_cost,
        )
