from dataclasses import dataclass
from typing import TypeAlias

import pandas as pd

from timetable_revision.domain.sigaa import Meeting


@dataclass(frozen=True)
class AllocationAtom:
    course_code: str
    section_code: str
    meeting: Meeting
    professor: str


@dataclass(frozen=True)
class ProfessorAtom:
    course_code: str
    section_code: str
    professor: str


@dataclass(frozen=True)
class TimeAtom:
    course_code: str
    section_code: str
    meeting_index: int
    meeting: Meeting


@dataclass(frozen=True)
class RoomAtom:
    course_code: str
    section_code: str
    meeting_index: int
    room: str


def _parse_meeting(value: str) -> Meeting:
    day, time_range = value.split(" ", 1)
    start_time, end_time = time_range.split("-", 1)

    return Meeting(
        day=day.strip(),
        start_time=start_time.strip(),
        end_time=end_time.strip(),
    )


class AllocationVariableMap:
    def __init__(
        self,
        candidates: pd.DataFrame,
    ):
        self._atom_to_variable = {}
        self._variable_to_atom = {}

        unique_candidates = (
            candidates[
                [
                    "disciplina",
                    "turma",
                    "horario",
                    "docente_candidato",
                ]
            ]
            .drop_duplicates()
        )

        for variable, row in enumerate(
            unique_candidates.itertuples(
                index=False
            ),
            start=1,
        ):
            atom = AllocationAtom(
                course_code=row.disciplina,
                section_code=row.turma,
                meeting=_parse_meeting(
                    row.horario
                ),
                professor=row.docente_candidato,
            )

            self._atom_to_variable[
                atom
            ] = variable

            self._variable_to_atom[
                variable
            ] = atom

    def get_variable(
        self,
        atom: AllocationAtom,
    ) -> int:
        return self._atom_to_variable[
            atom
        ]

    def get_atom(
        self,
        variable: int,
    ) -> AllocationAtom:
        return self._variable_to_atom[
            variable
        ]

    @property
    def max_variable(
        self,
    ) -> int:
        """
        Maior identificador SAT reservado.

        Nesta representação legada não existem
        variáveis auxiliares, portanto o maior ID
        coincide com a quantidade de átomos.
        """

        return len(
            self._atom_to_variable
        )

    def __len__(self) -> int:
        return len(
            self._atom_to_variable
        )


AllocationDecisionAtom: TypeAlias = (
    ProfessorAtom
    | TimeAtom
    | RoomAtom
)


class AllocationDecisionVariableMap:
    """
    Mapeia os átomos semânticos da grade para IDs SAT.

    Além das variáveis do domínio, o mapa mantém um
    namespace para variáveis auxiliares usadas apenas
    pela codificação CNF.

    Variáveis auxiliares não representam decisões da
    grade e, por isso, não são registradas como átomos.

    Consequentemente:

    - len(variable_map) conta apenas decisões reais;
    - max_variable inclui também IDs auxiliares;
    - seletores de crenças devem ser criados somente
      depois de max_variable.
    """

    def __init__(
        self,
        professor_candidates: pd.DataFrame,
        time_candidates: pd.DataFrame,
        room_candidates: pd.DataFrame
        | None = None,
    ):
        self._atom_to_variable: dict[
            AllocationDecisionAtom,
            int,
        ] = {}

        self._variable_to_atom: dict[
            int,
            AllocationDecisionAtom,
        ] = {}

        self._auxiliary_variables: list[
            int
        ] = []

        next_variable = 1

        unique_professors = (
            professor_candidates[
                [
                    "disciplina",
                    "turma",
                    "docente_candidato",
                ]
            ]
            .drop_duplicates()
        )

        for row in (
            unique_professors.itertuples(
                index=False
            )
        ):
            atom = ProfessorAtom(
                course_code=row.disciplina,
                section_code=row.turma,
                professor=(
                    row.docente_candidato
                ),
            )

            self._register(
                atom,
                next_variable,
            )

            next_variable += 1

        unique_times = (
            time_candidates[
                [
                    "disciplina",
                    "turma",
                    "meeting_index",
                    "horario_candidato",
                ]
            ]
            .drop_duplicates()
        )

        for row in unique_times.itertuples(
            index=False
        ):
            atom = TimeAtom(
                course_code=row.disciplina,
                section_code=row.turma,
                meeting_index=int(
                    row.meeting_index
                ),
                meeting=_parse_meeting(
                    row.horario_candidato
                ),
            )

            self._register(
                atom,
                next_variable,
            )

            next_variable += 1

        if room_candidates is not None:
            unique_rooms = (
                room_candidates[
                    [
                        "disciplina",
                        "turma",
                        "meeting_index",
                        "sala",
                    ]
                ]
                .drop_duplicates()
            )

            for row in (
                unique_rooms.itertuples(
                    index=False
                )
            ):
                atom = RoomAtom(
                    course_code=(
                        row.disciplina
                    ),
                    section_code=row.turma,
                    meeting_index=int(
                        row.meeting_index
                    ),
                    room=row.sala,
                )

                self._register(
                    atom,
                    next_variable,
                )

                next_variable += 1

        self._next_free_variable = (
            next_variable
        )

    def _register(
        self,
        atom: AllocationDecisionAtom,
        variable: int,
    ) -> None:
        if atom in self._atom_to_variable:
            raise ValueError(
                "Átomo duplicado no mapa "
                f"de variáveis: {atom}"
            )

        self._atom_to_variable[
            atom
        ] = variable

        self._variable_to_atom[
            variable
        ] = atom

    def get_variable(
        self,
        atom: AllocationDecisionAtom,
    ) -> int:
        return self._atom_to_variable[
            atom
        ]

    def get_atom(
        self,
        variable: int,
    ) -> AllocationDecisionAtom:
        return self._variable_to_atom[
            variable
        ]

    def new_auxiliary_variable(
        self,
    ) -> int:
        """
        Reserva um novo ID SAT para uso interno
        da codificação CNF.

        O ID não recebe um átomo semântico porque
        não representa professor, horário ou sala.
        """

        variable = (
            self._next_free_variable
        )

        self._next_free_variable += 1

        self._auxiliary_variables.append(
            variable
        )

        return variable

    def new_auxiliary_variables(
        self,
        count: int,
    ) -> tuple[int, ...]:
        """
        Reserva vários IDs auxiliares consecutivos.
        """

        if count < 0:
            raise ValueError(
                "count não pode ser negativo."
            )

        return tuple(
            self.new_auxiliary_variable()
            for _ in range(count)
        )

    @property
    def auxiliary_variables(
        self,
    ) -> tuple[int, ...]:
        return tuple(
            self._auxiliary_variables
        )

    def is_auxiliary_variable(
        self,
        variable: int,
    ) -> bool:
        return (
            variable
            in self._auxiliary_variables
        )

    @property
    def max_variable(
        self,
    ) -> int:
        """
        Maior ID SAT reservado até o momento.

        Diferentemente de len(self), inclui variáveis
        auxiliares.
        """

        return (
            self._next_free_variable
            - 1
        )

    def __len__(self) -> int:
        """
        Quantidade de variáveis semânticas do domínio.

        Variáveis auxiliares não entram nesta contagem.
        """

        return len(
            self._atom_to_variable
        )