from collections import defaultdict
from itertools import combinations, product

from tests.support.synthetic_timetable.domain.instance import TimetableInstance
from tests.support.synthetic_timetable.domain.models import Course
from tests.support.synthetic_timetable.encoding.variables import VariableMap


Clause = list[int]
CNF = list[Clause]


class HardConstraintEncoder:
    """Traduz restrições duras de timetabling para cláusulas CNF."""

    def __init__(
        self,
        instance: TimetableInstance,
        variable_map: VariableMap,
    ) -> None:
        self.instance = instance
        self.variable_map = variable_map

    def encode(self) -> CNF:
        """Gera todas as cláusulas duras da instância."""

        clauses: CNF = []

        clauses.extend(self._encode_each_course_exactly_once())
        clauses.extend(self._encode_room_conflicts())
        clauses.extend(self._encode_professor_conflicts())
        clauses.extend(self._encode_room_capacity())

        return clauses

    def _encode_each_course_exactly_once(self) -> CNF:
        """
        Garante que cada disciplina seja alocada em exatamente
        uma combinação de horário e sala.
        """

        clauses: CNF = []

        for course in self.instance.courses:
            course_variables = self._get_course_variables(course)

            # Ao menos uma alocação deve ser escolhida.
            clauses.append(course_variables)

            # No máximo uma alocação pode ser escolhida.
            for first_variable, second_variable in combinations(
                course_variables,
                2,
            ):
                clauses.append(
                    [-first_variable, -second_variable]
                )

        return clauses

    def _encode_room_conflicts(self) -> CNF:
        """
        Impede que duas disciplinas ocupem a mesma sala
        no mesmo horário.
        """

        clauses: CNF = []

        for timeslot in self.instance.timeslots:
            for room in self.instance.rooms:
                for first_course, second_course in combinations(
                    self.instance.courses,
                    2,
                ):
                    first_variable = self.variable_map.get(
                        course_id=first_course.id,
                        timeslot_id=timeslot.id,
                        room_id=room.id,
                    )

                    second_variable = self.variable_map.get(
                        course_id=second_course.id,
                        timeslot_id=timeslot.id,
                        room_id=room.id,
                    )

                    clauses.append(
                        [-first_variable, -second_variable]
                    )

        return clauses

    def _encode_professor_conflicts(self) -> CNF:
        """
        Impede que um professor ministre duas disciplinas
        no mesmo horário, mesmo em salas diferentes.
        """

        clauses: CNF = []
        courses_by_professor: dict[str, list[Course]] = defaultdict(list)

        for course in self.instance.courses:
            courses_by_professor[course.professor_id].append(course)

        for professor_courses in courses_by_professor.values():
            for first_course, second_course in combinations(
                professor_courses,
                2,
            ):
                for timeslot in self.instance.timeslots:
                    for first_room, second_room in product(
                        self.instance.rooms,
                        repeat=2,
                    ):
                        first_variable = self.variable_map.get(
                            course_id=first_course.id,
                            timeslot_id=timeslot.id,
                            room_id=first_room.id,
                        )

                        second_variable = self.variable_map.get(
                            course_id=second_course.id,
                            timeslot_id=timeslot.id,
                            room_id=second_room.id,
                        )

                        clauses.append(
                            [-first_variable, -second_variable]
                        )

        return clauses

    def _encode_room_capacity(self) -> CNF:
        """
        Proíbe alocações em salas cuja capacidade seja menor
        que a quantidade de alunos da disciplina.
        """

        clauses: CNF = []

        for course in self.instance.courses:
            for room in self.instance.rooms:
                if course.number_of_students <= room.capacity:
                    continue

                for timeslot in self.instance.timeslots:
                    variable = self.variable_map.get(
                        course_id=course.id,
                        timeslot_id=timeslot.id,
                        room_id=room.id,
                    )

                    clauses.append([-variable])

        return clauses

    def _get_course_variables(
        self,
        course: Course,
    ) -> list[int]:
        """Retorna todas as variáveis possíveis de uma disciplina."""

        return [
            self.variable_map.get(
                course_id=course.id,
                timeslot_id=timeslot.id,
                room_id=room.id,
            )
            for timeslot in self.instance.timeslots
            for room in self.instance.rooms
        ]