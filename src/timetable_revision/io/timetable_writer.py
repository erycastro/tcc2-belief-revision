import csv
from pathlib import Path

import pandas as pd

from timetable_revision.domain.allocation_changes import (
    AllocationChange,
)
from timetable_revision.domain.instance import (
    TimetableInstance,
)
from timetable_revision.domain.solution import (
    TimetableSolution,
)


def write_timetable_csv(
    solution: TimetableSolution,
    instance: TimetableInstance,
    path: str | Path,
) -> None:
    """
    Writer legado do modelo original do projeto.

    Mantido para preservar compatibilidade com
    experimentos e testes anteriores.
    """

    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    courses = {
        course.id: course
        for course in instance.courses
    }

    professors = {
        professor.id: professor
        for professor in instance.professors
    }

    allocation_by_slot_room = {}

    for assignment in solution.assignments:
        course = courses[
            assignment.course_id
        ]

        professor = professors[
            course.professor_id
        ]

        allocation_by_slot_room[
            (
                assignment.timeslot_id,
                assignment.room_id,
            )
        ] = (
            f"{course.name} "
            f"({professor.name})"
        )

    with open(
        path,
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        writer = csv.writer(
            file,
            delimiter=";",
        )

        writer.writerow(
            [
                "Dia",
                "Horário",
                *[
                    room.id
                    for room
                    in instance.rooms
                ],
            ]
        )

        for timeslot in instance.timeslots:
            row = [
                timeslot.day,
                timeslot.period,
            ]

            for room in instance.rooms:
                content = (
                    allocation_by_slot_room.get(
                        (
                            timeslot.id,
                            room.id,
                        ),
                        "",
                    )
                )

                row.append(content)

            writer.writerow(row)


def _validate_complete_allocation(
    allocations: pd.DataFrame,
) -> None:
    required_columns = {
        "disciplina",
        "turma",
        "meeting_index",
        "horario",
        "docente",
        "sala",
        "matriculados",
        "capacidade",
    }

    missing = (
        required_columns
        - set(allocations.columns)
    )

    if missing:
        raise ValueError(
            "Colunas ausentes na solução "
            "revisada completa: "
            f"{sorted(missing)}"
        )


def _allocation_output_columns(
    allocations: pd.DataFrame,
) -> list[str]:
    columns = [
        "disciplina",
    ]

    if (
        "disciplina_nome"
        in allocations.columns
    ):
        columns.append(
            "disciplina_nome"
        )

    columns.extend(
        [
            "turma",
            "meeting_index",
            "docente",
            "horario",
            "sala",
            "matriculados",
            "capacidade",
        ]
    )

    return columns


def write_allocation_solution_csv(
    allocations: pd.DataFrame,
    path: str | Path,
) -> None:
    """
    Salva a solução revisada completa.

    Uma linha representa uma ocorrência semanal
    de uma turma.

    Formato principal:

        disciplina
        disciplina_nome
        turma
        meeting_index
        docente
        horario
        sala
        matriculados
        capacidade

    disciplina_nome é opcional para manter
    compatibilidade com instâncias antigas.
    """

    _validate_complete_allocation(
        allocations
    )

    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output = allocations.copy()

    output = output.sort_values(
        [
            "disciplina",
            "turma",
            "meeting_index",
        ],
        kind="stable",
    ).reset_index(
        drop=True
    )

    columns = (
        _allocation_output_columns(
            output
        )
    )

    output[
        columns
    ].to_csv(
        path,
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )


def write_allocation_solution_by_professor_csv(
    allocations: pd.DataFrame,
    path: str | Path,
) -> None:
    """
    Salva uma visão da solução completa
    organizada por professor.

    Essa representação é útil para inspeção
    humana e para apresentação dos resultados.
    """

    _validate_complete_allocation(
        allocations
    )

    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output = allocations.copy()

    output = output.sort_values(
        [
            "docente",
            "disciplina",
            "turma",
            "meeting_index",
        ],
        kind="stable",
    ).reset_index(
        drop=True
    )

    columns = [
        "docente",
        "disciplina",
    ]

    if (
        "disciplina_nome"
        in output.columns
    ):
        columns.append(
            "disciplina_nome"
        )

    columns.extend(
        [
            "turma",
            "meeting_index",
            "horario",
            "sala",
            "matriculados",
            "capacidade",
        ]
    )

    output[
        columns
    ].to_csv(
        path,
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )


def write_allocation_changes_csv(
    changes: tuple[
        AllocationChange,
        ...,
    ],
    path: str | Path,
) -> None:
    """
    Salva apenas as alterações realizadas.

    Cada linha representa uma decisão alterada:

        professor
        horario
        sala

    Isso permite analisar as alterações
    programaticamente sem depender do relatório
    textual.
    """

    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    rows = []

    for change in changes:
        base = {
            "disciplina": (
                change.course_code
            ),
            "disciplina_nome": (
                change.course_name or ""
            ),
            "turma": (
                change.section_code
            ),
        }

        if (
            change.old_professor
            != change.new_professor
        ):
            rows.append(
                {
                    **base,
                    "meeting_index": "",
                    "tipo": "professor",
                    "valor_anterior": (
                        change.old_professor
                    ),
                    "valor_novo": (
                        change.new_professor
                    ),
                }
            )

        for meeting_change in (
            change.meeting_changes
        ):
            if (
                meeting_change.old_schedule
                != meeting_change.new_schedule
            ):
                rows.append(
                    {
                        **base,
                        "meeting_index": (
                            meeting_change.meeting_index
                        ),
                        "tipo": "horario",
                        "valor_anterior": (
                            meeting_change.old_schedule
                        ),
                        "valor_novo": (
                            meeting_change.new_schedule
                        ),
                    }
                )

            if (
                meeting_change.old_room
                != meeting_change.new_room
            ):
                rows.append(
                    {
                        **base,
                        "meeting_index": (
                            meeting_change.meeting_index
                        ),
                        "tipo": "sala",
                        "valor_anterior": (
                            meeting_change.old_room
                        ),
                        "valor_novo": (
                            meeting_change.new_room
                        ),
                    }
                )

    columns = [
        "disciplina",
        "disciplina_nome",
        "turma",
        "meeting_index",
        "tipo",
        "valor_anterior",
        "valor_novo",
    ]

    output = pd.DataFrame(
        rows,
        columns=columns,
    )

    output.to_csv(
        path,
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )