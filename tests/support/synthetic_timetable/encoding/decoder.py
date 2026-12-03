from collections.abc import Sequence

from tests.support.synthetic_timetable.domain.solution import TimetableSolution
from tests.support.synthetic_timetable.encoding.variables import VariableMap


class TimetableDecoder:
    """Converte um modelo SAT em uma solução de timetabling."""

    def __init__(self, variable_map: VariableMap) -> None:
        self.variable_map = variable_map

    def decode(self, model: Sequence[int]) -> TimetableSolution:
        """
        Transforma as variáveis verdadeiras do modelo SAT
        em alocações de disciplinas.
        """

        positive_assignment_variables = sorted(
            literal
            for literal in model
            if literal > 0
            and self.variable_map.contains_variable(literal)
        )

        assignments = tuple(
            self.variable_map.decode(variable)
            for variable in positive_assignment_variables
        )

        return TimetableSolution(assignments=assignments)