from pathlib import Path

from timetable_revision.domain.allocation_perturbations import (
    ProfessorUnavailable,
)
from timetable_revision.io.allocation_perturbation_loader import (
    load_allocation_perturbations,
)


DATA_FILE = Path(
    "data/sigaa/perturbacoes_alocacao.csv"
)


def test_loads_professor_unavailability():
    perturbations = (
        load_allocation_perturbations(
            DATA_FILE
        )
    )

    assert len(perturbations) == 1

    perturbation = perturbations[0]

    assert isinstance(
        perturbation,
        ProfessorUnavailable,
    )

    assert (
        perturbation.professor
        == "RENAN GOMES VIEIRA"
    )

    assert (
        perturbation.meeting.day
        == "QUI"
    )

    assert (
        perturbation.meeting.start_time
        == "10:00"
    )

    assert (
        perturbation.meeting.end_time
        == "12:00"
    )