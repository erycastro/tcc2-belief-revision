import pandas as pd

from timetable_revision.io.sigaa_dataframe import (
    collapse_allocations_to_sigaa,
)


def test_collapses_allocations_back_to_sigaa():

    allocations = pd.DataFrame([
        {
            "disciplina": "QXD0176",
            "turma": "01A",
            "meeting_index": index,
            "horario": horario,
            "docente": "PROFESSOR A",
            "sala": "SALA A",
            "matriculados": 30,
            "capacidade": 40,
        }
        for index, horario in enumerate([
            "QUI 10:00-12:00",
            "SEX 10:00-12:00",
        ])
    ])

    sigaa = collapse_allocations_to_sigaa(
        allocations
    )

    assert len(sigaa) == 1

    row = sigaa.iloc[0]

    assert row["disciplina"] == "QXD0176"
    assert row["turma"] == "01A"
    assert row["docente"] == "PROFESSOR A"

    assert row["horarios"] == (
        "QUI 10:00-12:00|SEX 10:00-12:00"
    )

    assert row["matriculados"] == 30
    assert row["capacidade"] == 40
