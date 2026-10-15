from pathlib import Path

from timetable_revision.domain.sigaa_perturbations import (
    SectionTimeUnavailable,
)
from timetable_revision.io.sigaa_perturbation_loader import (
    load_sigaa_perturbations,
)


DATA_FILE = Path(
    "data/sigaa/perturbacoes.csv"
)


def test_loads_sigaa_perturbations():
    perturbations = load_sigaa_perturbations(
        DATA_FILE
    )

    assert len(perturbations) == 1

    perturbation = perturbations[0]

    assert isinstance(
        perturbation,
        SectionTimeUnavailable,
    )

    assert perturbation.course_code == "QXD0176"
    assert perturbation.section_code == "01A"

    assert perturbation.meeting.day == "QUI"
    assert perturbation.meeting.start_time == "10:00"
    assert perturbation.meeting.end_time == "12:00"