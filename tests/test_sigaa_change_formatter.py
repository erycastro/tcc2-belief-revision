from pathlib import Path

from timetable_revision.application.sigaa_revision_pipeline import (
    run_sigaa_kernel_revision,
)
from timetable_revision.domain.sigaa import Meeting
from timetable_revision.domain.sigaa_perturbations import (
    SectionTimeUnavailable,
)
from timetable_revision.io.sigaa_csv_loader import (
    load_sigaa_input,
)
from timetable_revision.presentation.sigaa_change_formatter import (
    format_sigaa_changes,
)


DATA_FILE = Path("data/sigaa/turmas.csv")


def test_formats_sigaa_changes():
    sigaa_input = load_sigaa_input(
        DATA_FILE
    )

    perturbation = SectionTimeUnavailable(
        course_code="QXD0176",
        section_code="01A",
        meeting=Meeting(
            day="QUI",
            start_time="10:00",
            end_time="12:00",
        ),
    )

    result = run_sigaa_kernel_revision(
        sigaa_input,
        (perturbation,),
    )

    report = format_sigaa_changes(
        result.changes,
        sigaa_input,
    )

    assert "QXD0176" in report
    assert "Turma 01A" in report
    assert "RENAN GOMES VIEIRA" in report

    assert "Antes:" in report
    assert "Depois:" in report

    assert "QUI 10:00-12:00" in report


def test_formats_no_changes():
    sigaa_input = load_sigaa_input(
        DATA_FILE
    )

    report = format_sigaa_changes(
        (),
        sigaa_input,
    )

    assert report == (
        "Nenhuma alteração foi necessária."
    )