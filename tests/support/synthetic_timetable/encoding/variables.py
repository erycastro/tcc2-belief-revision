from itertools import product

from tests.support.synthetic_timetable.domain.instance import TimetableInstance
from tests.support.synthetic_timetable.domain.models import Assignment

class VariableMap:
    """
    Faz o mapeamento entre alocações de timetabling e variáveis SAT.

    Cada combinação (disciplina, horário, sala) recebe um inteiro
    positivo, pois os solucionadores SAT representam variáveis
    proposicionais dessa forma.
    """

    def __init__(self, instance: TimetableInstance) -> None:
        self._assignment_to_variable: dict[Assignment, int] = {}
        self._variable_to_assignment: dict[int, Assignment] = {}

        self._build(instance)

    def _build(self, instance: TimetableInstance) -> None:
        """
        Cria uma variável para cada combinação possível de
        disciplina, horário e sala.
        """

        combinations = product(
            instance.courses,
            instance.timeslots,
            instance.rooms,
        )

        for variable, (course, timeslot, room) in enumerate(
            combinations,
            start=1,
        ):
            assignment = Assignment(
                course_id=course.id,
                timeslot_id=timeslot.id,
                room_id=room.id,
            )

            self._assignment_to_variable[assignment] = variable
            self._variable_to_assignment[variable] = assignment

    def get(
        self,
        course_id: str,
        timeslot_id: str,
        room_id: str,
    ) -> int:
        """Retorna a variável SAT associada a uma alocação."""

        assignment = Assignment(
            course_id=course_id,
            timeslot_id=timeslot_id,
            room_id=room_id,
        )

        try:
            return self._assignment_to_variable[assignment]
        except KeyError as error:
            raise KeyError(
                "Não existe variável SAT para a alocação "
                f"{assignment}."
            ) from error

    def decode(self, variable: int) -> Assignment:
        """Retorna a alocação associada a uma variável SAT."""

        normalized_variable = abs(variable)

        try:
            return self._variable_to_assignment[normalized_variable]
        except KeyError as error:
            raise KeyError(
                f"A variável SAT {variable} não está registrada."
            ) from error

    def contains_variable(self, variable: int) -> bool:
        """Verifica se uma variável pertence ao mapa de alocações"""

        return abs(variable) in self._variable_to_assignment

    def __len__(self) -> int:
        """Retorna a quantidade total de variáveis criadas."""

        return len(self._assignment_to_variable)