from collections.abc import Sequence

from tests.support.synthetic_timetable.domain.beliefs import Belief, BeliefBase
from tests.support.synthetic_timetable.encoding.constraints import CNF
from tests.support.synthetic_timetable.encoding.variables import VariableMap


class BeliefEncoder:
    """
    Codifica crenças usando variáveis seletoras.

    Cada crença possui uma variável seletora própria. Quando o
    seletor é assumido como verdadeiro, a alocação correspondente
    passa a ser obrigatória.
    """

    def __init__(
        self,
        belief_base: BeliefBase,
        variable_map: VariableMap,
    ) -> None:
        self.belief_base = belief_base
        self.variable_map = variable_map

        self._belief_id_to_selector: dict[str, int] = {}
        self._selector_to_belief: dict[int, Belief] = {}

        self._build_selector_map()

    def _build_selector_map(self) -> None:
        """
        Cria seletores depois das variáveis de alocação,
        evitando colisões entre os dois tipos de variável.
        """

        first_selector = len(self.variable_map) + 1

        for offset, belief in enumerate(self.belief_base.beliefs):
            selector = first_selector + offset

            self._belief_id_to_selector[belief.id] = selector
            self._selector_to_belief[selector] = belief

    def encode(self) -> CNF:
        """
        Gera uma cláusula condicional para cada crença.

        A cláusula (-seletor ou alocação) significa:

        se o seletor estiver ativo, a alocação deverá ser verdadeira.
        """

        clauses: CNF = []

        for belief in self.belief_base.beliefs:
            selector = self.selector_for(belief.id)

            assignment_variable = self.variable_map.get(
                course_id=belief.assignment.course_id,
                timeslot_id=belief.assignment.timeslot_id,
                room_id=belief.assignment.room_id,
            )

            clauses.append(
                [-selector, assignment_variable]
            )

        return clauses

    @property
    def assumptions(self) -> tuple[int, ...]:
        """Retorna todos os seletores, ativando todas as crenças."""

        return tuple(
            self._belief_id_to_selector[belief.id]
            for belief in self.belief_base.beliefs
        )

    def selector_for(self, belief_id: str) -> int:
        """Retorna o seletor associado a uma crença."""

        try:
            return self._belief_id_to_selector[belief_id]
        except KeyError as error:
            raise KeyError(
                f"A crença {belief_id!r} não está registrada."
            ) from error

    def belief_for_selector(self, selector: int) -> Belief:
        """Retorna a crença associada a uma variável seletora."""

        normalized_selector = abs(selector)

        try:
            return self._selector_to_belief[normalized_selector]
        except KeyError as error:
            raise KeyError(
                f"O seletor {selector} não está registrado."
            ) from error

    def beliefs_from_core(
        self,
        core: Sequence[int],
    ) -> tuple[Belief, ...]:
        """Converte um núcleo insatisfatível em crenças."""

        return tuple(
            self.belief_for_selector(selector)
            for selector in core
        )