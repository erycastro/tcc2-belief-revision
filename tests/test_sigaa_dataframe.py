from pathlib import Path
import pandas as pd

from timetable_revision.io.professor_preferences_loader import (
    load_professor_preferences,
)
from timetable_revision.io.sigaa_dataframe import (
    build_allocation_candidates,
    explode_sigaa_allocations,
    load_sigaa_dataframe,
    build_room_decision_candidates,
    build_professor_decision_candidates,
    build_time_decision_candidates,
)


SIGAA_FILE = Path(
    "data/sigaa/turmas.csv"
)

PREFERENCES_FILE = Path(
    "data/sigaa/preferencias.csv"
)


def test_explodes_sigaa_allocations():
    dataframe = load_sigaa_dataframe(
        SIGAA_FILE
    )

    allocations = explode_sigaa_allocations(
        dataframe
    )

    assert len(allocations) == 6

    first = allocations.iloc[0]

    assert first["disciplina"] == "QXD0176"
    assert first["turma"] == "01A"
    assert (
        first["docente_atual"]
        == "RENAN GOMES VIEIRA"
    )
    assert first["horario"] == "QUI 10:00-12:00"


def test_builds_allocation_candidates():
    dataframe = load_sigaa_dataframe(
        SIGAA_FILE
    )

    allocations = explode_sigaa_allocations(
        dataframe
    )

    preferences = load_professor_preferences(
        PREFERENCES_FILE
    )

    candidates = build_allocation_candidates(
        allocations,
        preferences,
    )

    selected = candidates[
        (
            candidates["disciplina"]
            == "QXD0176"
        )
        & (
            candidates["turma"]
            == "01A"
        )
        & (
            candidates["horario"]
            == "QUI 10:00-12:00"
        )
    ]

    assert set(
        selected["docente_candidato"]
    ) == {
        "RENAN GOMES VIEIRA",
        "ATILIO GOMES LUIZ",
    }

    assert set(
        selected["prioridade"]
    ) == {
        1,
        2,
    }

def test_course_name_is_preserved_in_decision_candidates():
    allocations = pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "disciplina_nome":
                    "APRENDIZADO DE MÁQUINA",
                "turma": "01A",
                "horario":
                    "QUI 10:00-12:00",
                "docente_atual": "RENAN",
                "matriculados": 30,
                "capacidade": 40,
            }
        ]
    )

    preferences = pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "docente": "RENAN",
                "prioridade": 1,
            }
        ]
    )

    professor_candidates = (
        build_professor_decision_candidates(
            allocations,
            preferences,
        )
    )

    time_candidates = (
        build_time_decision_candidates(
            allocations
        )
    )

    assert (
        professor_candidates.loc[
            0,
            "disciplina_nome",
        ]
        == "APRENDIZADO DE MÁQUINA"
    )

    assert (
        time_candidates.loc[
            0,
            "disciplina_nome",
        ]
        == "APRENDIZADO DE MÁQUINA"
    )

def test_course_name_is_preserved_in_room_candidates():
    allocations = pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "disciplina_nome":
                    "APRENDIZADO DE MÁQUINA",
                "turma": "01A",
                "horario":
                    "QUI 10:00-12:00",
                "docente_atual": "RENAN",
                "matriculados": 30,
                "capacidade": 40,
            }
        ]
    )

    rooms = pd.DataFrame(
        [
            {
                "sala": "SALA A",
                "capacidade": 40,
            }
        ]
    )

    candidates = (
        build_room_decision_candidates(
            allocations,
            rooms,
        )
    )

    assert (
        candidates.loc[
            0,
            "disciplina_nome",
        ]
        == "APRENDIZADO DE MÁQUINA"
    )