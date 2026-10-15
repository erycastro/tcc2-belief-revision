from pathlib import Path

from timetable_revision.io.professor_preferences_loader import (
    load_professor_preferences,
)
from timetable_revision.io.sigaa_dataframe import (
    build_allocation_candidates,
    explode_sigaa_allocations,
    load_sigaa_dataframe,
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