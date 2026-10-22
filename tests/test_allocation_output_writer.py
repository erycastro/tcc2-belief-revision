import pandas as pd

from timetable_revision.domain.allocation_changes import (
    AllocationChange,
    MeetingAllocationChange,
)
from timetable_revision.io.timetable_writer import (
    write_allocation_changes_csv,
    write_allocation_solution_by_professor_csv,
    write_allocation_solution_csv,
)


def _build_solution():
    return pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "disciplina_nome":
                    "APRENDIZADO DE MÁQUINA",
                "turma": "01A",
                "meeting_index": 1,
                "docente": "RENAN",
                "horario":
                    "SEX 10:00-12:00",
                "sala": "SALA B",
                "matriculados": 30,
                "capacidade": 40,
            },
            {
                "disciplina": "QXD0176",
                "disciplina_nome":
                    "APRENDIZADO DE MÁQUINA",
                "turma": "01A",
                "meeting_index": 0,
                "docente": "RENAN",
                "horario":
                    "QUI 10:00-12:00",
                "sala": "SALA A",
                "matriculados": 30,
                "capacidade": 40,
            },
            {
                "disciplina": "QXD0007",
                "disciplina_nome":
                    "PROGRAMAÇÃO ORIENTADA "
                    "A OBJETOS",
                "turma": "02A",
                "meeting_index": 0,
                "docente": "BRUNO",
                "horario":
                    "SEG 08:00-10:00",
                "sala": "SALA C",
                "matriculados": 25,
                "capacidade": 35,
            },
        ]
    )


def test_writes_complete_revised_solution(
    tmp_path,
):
    solution = _build_solution()

    path = (
        tmp_path
        / "solution_revised.csv"
    )

    write_allocation_solution_csv(
        solution,
        path,
    )

    result = pd.read_csv(
        path,
        sep=";",
        encoding="utf-8-sig",
    )

    assert list(
        result.columns
    ) == [
        "disciplina",
        "disciplina_nome",
        "turma",
        "meeting_index",
        "docente",
        "horario",
        "sala",
        "matriculados",
        "capacidade",
    ]

    assert len(result) == 3

    qxd0176 = result[
        result["disciplina"]
        == "QXD0176"
    ]

    assert list(
        qxd0176["meeting_index"]
    ) == [0, 1]

    assert list(
        qxd0176["sala"]
    ) == [
        "SALA A",
        "SALA B",
    ]


def test_writes_solution_ordered_by_professor(
    tmp_path,
):
    solution = _build_solution()

    path = (
        tmp_path
        / "solution_by_professor.csv"
    )

    write_allocation_solution_by_professor_csv(
        solution,
        path,
    )

    result = pd.read_csv(
        path,
        sep=";",
        encoding="utf-8-sig",
    )

    assert list(
        result["docente"]
    ) == [
        "BRUNO",
        "RENAN",
        "RENAN",
    ]

    assert list(
        result.columns
    ) == [
        "docente",
        "disciplina",
        "disciplina_nome",
        "turma",
        "meeting_index",
        "horario",
        "sala",
        "matriculados",
        "capacidade",
    ]


def test_writes_changes_csv(
    tmp_path,
):
    changes = (
        AllocationChange(
            course_code="QXD0176",
            course_name=(
                "APRENDIZADO DE MÁQUINA"
            ),
            section_code="01A",
            old_professor="RENAN",
            new_professor="ATILIO",
            schedules=(
                "QUI 13:30-15:30",
            ),
            meeting_changes=(
                MeetingAllocationChange(
                    meeting_index=0,
                    old_schedule=(
                        "QUI 10:00-12:00"
                    ),
                    new_schedule=(
                        "QUI 13:30-15:30"
                    ),
                    old_room="SALA A",
                    new_room="SALA C",
                ),
            ),
        ),
    )

    path = (
        tmp_path
        / "changes.csv"
    )

    write_allocation_changes_csv(
        changes,
        path,
    )

    result = pd.read_csv(
        path,
        sep=";",
        encoding="utf-8-sig",
    )

    assert len(result) == 3

    assert set(
        result["tipo"]
    ) == {
        "professor",
        "horario",
        "sala",
    }

    room_change = result[
        result["tipo"] == "sala"
    ].iloc[0]

    assert (
        room_change["valor_anterior"]
        == "SALA A"
    )

    assert (
        room_change["valor_novo"]
        == "SALA C"
    )

    assert (
        room_change["disciplina_nome"]
        == "APRENDIZADO DE MÁQUINA"
    )