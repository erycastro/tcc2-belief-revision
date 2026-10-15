import pandas as pd

from timetable_revision.encoding.allocation_variables import (
    AllocationVariableMap,
)


ALLOCATION_COLUMNS = [
    "disciplina",
    "turma",
    "horario",
    "docente",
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