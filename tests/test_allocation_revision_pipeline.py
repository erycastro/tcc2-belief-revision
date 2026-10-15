from pathlib import Path

from timetable_revision.application.allocation_revision_pipeline import (
    run_allocation_kernel_revision,
    run_allocation_partial_meet_revision,
)
from timetable_revision.domain.allocation_perturbations import (
    ProfessorUnavailable,
)
from timetable_revision.domain.sigaa import (
    Meeting,
)
from timetable_revision.io.professor_preferences_loader import (
    load_professor_preferences,
)
from timetable_revision.io.sigaa_dataframe import (
    load_sigaa_dataframe,
)


SIGAA_FILE = Path(
    "data/sigaa/turmas.csv"
)

PREFERENCES_FILE = Path(
    "data/sigaa/preferencias.csv"
)


def _load_inputs():
    sigaa = load_sigaa_dataframe(
        SIGAA_FILE
    )

    preferences = (
        load_professor_preferences(
            PREFERENCES_FILE
        )
    )

    perturbations = (
        ProfessorUnavailable(
            professor="RENAN GOMES VIEIRA",
            meeting=Meeting(
                "QUI",
                "10:00",
                "12:00",
            ),
        ),
    )

    return (
        sigaa,
        preferences,
        perturbations,
    )


def _assert_professor_was_replaced(
    revised_sigaa,
):
    section = revised_sigaa[
        (
            revised_sigaa["disciplina"]
            == "QXD0176"
        )
        & (
            revised_sigaa["turma"]
            == "01A"
        )
    ]

    assert len(section) == 1

    row = section.iloc[0]

    assert (
        row["docente"]
        == "ATILIO GOMES LUIZ"
    )

    assert (
        row["horarios"]
        == (
            "QUI 10:00-12:00|"
            "SEX 10:00-12:00"
        )
    )


def test_kernel_revises_professor_allocation():
    (
        sigaa,
        preferences,
        perturbations,
    ) = _load_inputs()

    result = (
        run_allocation_kernel_revision(
            sigaa,
            preferences,
            perturbations,
        )
    )

    _assert_professor_was_replaced(
        result.revised_sigaa
    )


def test_partial_meet_revises_professor_allocation():
    (
        sigaa,
        preferences,
        perturbations,
    ) = _load_inputs()

    result = (
        run_allocation_partial_meet_revision(
            sigaa,
            preferences,
            perturbations,
        )
    )

    _assert_professor_was_replaced(
        result.revised_sigaa
    )