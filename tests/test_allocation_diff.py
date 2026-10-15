from pathlib import Path

from timetable_revision.application.allocation_revision_pipeline import (
    run_allocation_kernel_revision,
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
from timetable_revision.presentation.allocation_change_formatter import (
    format_allocation_changes,
)


SIGAA_FILE = Path(
    "data/sigaa/turmas.csv"
)

PREFERENCES_FILE = Path(
    "data/sigaa/preferencias.csv"
)


def _run_revision():
    sigaa = load_sigaa_dataframe(
        SIGAA_FILE
    )

    preferences = (
        load_professor_preferences(
            PREFERENCES_FILE
        )
    )

    result = run_allocation_kernel_revision(
        sigaa,
        preferences,
        (
            ProfessorUnavailable(
                professor=(
                    "RENAN GOMES VIEIRA"
                ),
                meeting=Meeting(
                    "QUI",
                    "10:00",
                    "12:00",
                ),
            ),
        ),
    )

    return result


def test_detects_professor_change():
    result = _run_revision()

    assert len(result.changes) == 1

    change = result.changes[0]

    assert change.course_code == "QXD0176"
    assert change.section_code == "01A"

    assert (
        change.old_professor
        == "RENAN GOMES VIEIRA"
    )

    assert (
        change.new_professor
        == "ATILIO GOMES LUIZ"
    )


def test_formats_professor_change():
    result = _run_revision()

    report = format_allocation_changes(
        result.changes
    )

    assert "QXD0176" in report
    assert "Turma 01A" in report

    assert (
        "RENAN GOMES VIEIRA"
        in report
    )

    assert (
        "ATILIO GOMES LUIZ"
        in report
    )

    assert "QUI 10:00-12:00" in report
    assert "SEX 10:00-12:00" in report