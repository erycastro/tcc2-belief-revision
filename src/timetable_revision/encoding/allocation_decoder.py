import pandas as pd

from timetable_revision.encoding.allocation_variables import (
    AllocationDecisionVariableMap,
    AllocationVariableMap,
    ProfessorAtom,
    RoomAtom,
    TimeAtom,
)


ALLOCATION_COLUMNS = [
    "disciplina",
    "turma",
    "horario",
    "docente",
    "matriculados",
    "capacidade",
]


ALLOCATION_DECISION_COLUMNS = [
    "disciplina",
    "turma",
    "meeting_index",
    "horario",
    "docente",
    "sala",
    "matriculados",
    "capacidade",
]


class AllocationDecoder:
    def __init__(
        self,
        variable_map: AllocationVariableMap,
        candidates: pd.DataFrame,
    ):
        self.variable_map = variable_map

        metadata = (
            candidates[
                [
                    "disciplina",
                    "turma",
                    "horario",
                    "matriculados",
                    "capacidade",
                ]
            ]
            .drop_duplicates()
        )

        self._metadata = {
            (
                row.disciplina,
                row.turma,
                row.horario,
            ): (
                row.matriculados,
                row.capacidade,
            )
            for row in metadata.itertuples(
                index=False
            )
        }

    def decode(
        self,
        model: tuple[int, ...],
    ) -> pd.DataFrame:
        rows = []

        for literal in model:
            if literal <= 0:
                continue

            # Ignora seletores das crenças.
            if literal > len(
                self.variable_map
            ):
                continue

            atom = self.variable_map.get_atom(
                literal
            )

            horario = (
                f"{atom.meeting.day} "
                f"{atom.meeting.start_time}-"
                f"{atom.meeting.end_time}"
            )

            matriculados, capacidade = (
                self._metadata[
                    (
                        atom.course_code,
                        atom.section_code,
                        horario,
                    )
                ]
            )

            rows.append(
                {
                    "disciplina": (
                        atom.course_code
                    ),
                    "turma": (
                        atom.section_code
                    ),
                    "horario": horario,
                    "docente": (
                        atom.professor
                    ),
                    "matriculados": (
                        matriculados
                    ),
                    "capacidade": (
                        capacidade
                    ),
                }
            )

        return pd.DataFrame(
            rows,
            columns=ALLOCATION_COLUMNS,
        )


class AllocationDecisionDecoder:
    def __init__(
        self,
        variable_map: AllocationDecisionVariableMap,
        professor_candidates: pd.DataFrame,
    ):
        self.variable_map = variable_map

        sections = (
            professor_candidates[
                [
                    "disciplina",
                    "turma",
                    "matriculados",
                    "capacidade",
                ]
            ]
            .drop_duplicates()
        )

        self._metadata = {}

        self._section_order = []

        for row in sections.itertuples(
            index=False
        ):
            key = (
                row.disciplina,
                row.turma,
            )

            if key not in self._metadata:
                self._section_order.append(
                    key
                )

            self._metadata[key] = (
                row.matriculados,
                row.capacidade,
            )

        # Mantém compatibilidade com o modelo
        # anterior, que não possuía salas.
        self._room_aware = any(
            isinstance(
                self.variable_map.get_atom(
                    variable
                ),
                RoomAtom,
            )
            for variable in range(
                1,
                len(self.variable_map) + 1,
            )
        )

    def decode(
        self,
        model: tuple[int, ...],
    ) -> pd.DataFrame:
        selected_professors: dict[
            tuple[str, str],
            str,
        ] = {}

        selected_times: dict[
            tuple[str, str, int],
            TimeAtom,
        ] = {}

        selected_rooms: dict[
            tuple[str, str, int],
            RoomAtom,
        ] = {}

        for literal in model:
            if literal <= 0:
                continue

            # Seletores das crenças ficam depois
            # das variáveis de domínio.
            if literal > len(
                self.variable_map
            ):
                continue

            atom = self.variable_map.get_atom(
                literal
            )

            if isinstance(
                atom,
                ProfessorAtom,
            ):
                key = (
                    atom.course_code,
                    atom.section_code,
                )

                if key in selected_professors:
                    raise ValueError(
                        "Mais de um professor foi "
                        "selecionado para a turma "
                        f"{atom.course_code}/"
                        f"{atom.section_code}."
                    )

                selected_professors[
                    key
                ] = atom.professor

            elif isinstance(
                atom,
                TimeAtom,
            ):
                key = (
                    atom.course_code,
                    atom.section_code,
                    atom.meeting_index,
                )

                if key in selected_times:
                    raise ValueError(
                        "Mais de um horário foi "
                        "selecionado para a mesma "
                        "ocorrência: "
                        f"{atom.course_code}/"
                        f"{atom.section_code}/"
                        f"{atom.meeting_index}."
                    )

                selected_times[key] = atom

            elif isinstance(
                atom,
                RoomAtom,
            ):
                key = (
                    atom.course_code,
                    atom.section_code,
                    atom.meeting_index,
                )

                if key in selected_rooms:
                    raise ValueError(
                        "Mais de uma sala foi "
                        "selecionada para a mesma "
                        "ocorrência: "
                        f"{atom.course_code}/"
                        f"{atom.section_code}/"
                        f"{atom.meeting_index}."
                    )

                selected_rooms[key] = atom

        rows = []

        for section_key in (
            self._section_order
        ):
            course_code, section_code = (
                section_key
            )

            if (
                section_key
                not in selected_professors
            ):
                raise ValueError(
                    "Nenhum professor selecionado "
                    "para a turma "
                    f"{course_code}/"
                    f"{section_code}."
                )

            professor = (
                selected_professors[
                    section_key
                ]
            )

            section_times = [
                atom
                for (
                    atom_course,
                    atom_section,
                    _,
                ), atom
                in selected_times.items()
                if (
                    atom_course
                    == course_code
                    and atom_section
                    == section_code
                )
            ]

            if not section_times:
                raise ValueError(
                    "Nenhum horário selecionado "
                    "para a turma "
                    f"{course_code}/"
                    f"{section_code}."
                )

            section_times.sort(
                key=lambda atom: (
                    atom.meeting_index
                )
            )

            (
                matriculados,
                capacidade,
            ) = self._metadata[
                section_key
            ]

            for atom in section_times:
                meeting_key = (
                    course_code,
                    section_code,
                    atom.meeting_index,
                )

                horario = (
                    f"{atom.meeting.day} "
                    f"{atom.meeting.start_time}-"
                    f"{atom.meeting.end_time}"
                )

                if self._room_aware:
                    if (
                        meeting_key
                        not in selected_rooms
                    ):
                        raise ValueError(
                            "Nenhuma sala selecionada "
                            "para a ocorrência "
                            f"{course_code}/"
                            f"{section_code}/"
                            f"{atom.meeting_index}."
                        )

                    room = (
                        selected_rooms[
                            meeting_key
                        ].room
                    )

                    rows.append(
                        {
                            "disciplina": (
                                course_code
                            ),
                            "turma": (
                                section_code
                            ),
                            "meeting_index": (
                                atom.meeting_index
                            ),
                            "horario": horario,
                            "docente": professor,
                            "sala": room,
                            "matriculados": (
                                matriculados
                            ),
                            "capacidade": (
                                capacidade
                            ),
                        }
                    )

                else:
                    rows.append(
                        {
                            "disciplina": (
                                course_code
                            ),
                            "turma": (
                                section_code
                            ),
                            "horario": horario,
                            "docente": professor,
                            "matriculados": (
                                matriculados
                            ),
                            "capacidade": (
                                capacidade
                            ),
                        }
                    )

        if self._room_aware:
            return pd.DataFrame(
                rows,
                columns=(
                    ALLOCATION_DECISION_COLUMNS
                ),
            )

        return pd.DataFrame(
            rows,
            columns=ALLOCATION_COLUMNS,
        )