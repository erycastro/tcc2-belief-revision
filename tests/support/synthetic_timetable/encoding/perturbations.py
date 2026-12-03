from tests.support.synthetic_timetable.domain.instance import TimetableInstance
from tests.support.synthetic_timetable.domain.perturbations import (
    Perturbation,
    RoomUnavailable,
)
from tests.support.synthetic_timetable.encoding.constraints import CNF
from tests.support.synthetic_timetable.encoding.variables import VariableMap


class PerturbationEncoder:
    """Traduz novas informações do domínio para cláusulas CNF."""

    def __init__(
        self,
        instance: TimetableInstance,
        variable_map: VariableMap,
    ) -> None:
        self.instance = instance
        self.variable_map = variable_map

    def encode(self, perturbation: Perturbation) -> CNF:
        """Codifica uma perturbação conforme seu tipo."""

        if isinstance(perturbation, RoomUnavailable):
            return self._encode_room_unavailable(perturbation)

        raise TypeError(
            "Tipo de perturbação não suportado: "
            f"{type(perturbation).__name__}."
        )

    def _encode_room_unavailable(
        self,
        perturbation: RoomUnavailable,
    ) -> CNF:
        """
        Proíbe toda disciplina de utilizar a sala no horário
        informado pela perturbação.
        """

        self._validate_room_id(perturbation.room_id)
        self._validate_timeslot_id(perturbation.timeslot_id)

        clauses: CNF = []

        for course in self.instance.courses:
            variable = self.variable_map.get(
                course_id=course.id,
                timeslot_id=perturbation.timeslot_id,
                room_id=perturbation.room_id,
            )

            clauses.append([-variable])

        return clauses

    def _validate_room_id(self, room_id: str) -> None:
        room_ids = {
            room.id
            for room in self.instance.rooms
        }

        if room_id not in room_ids:
            raise ValueError(
                f"A sala {room_id!r} não existe na instância."
            )

    def _validate_timeslot_id(self, timeslot_id: str) -> None:
        timeslot_ids = {
            timeslot.id
            for timeslot in self.instance.timeslots
        }

        if timeslot_id not in timeslot_ids:
            raise ValueError(
                f"O horário {timeslot_id!r} não existe na instância."
            )