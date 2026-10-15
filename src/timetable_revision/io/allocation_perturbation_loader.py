from pathlib import Path

import pandas as pd

from timetable_revision.domain.allocation_perturbations import (
    AllocationPerturbation,
    ProfessorUnavailable,
)
from timetable_revision.domain.sigaa import Meeting


def load_allocation_perturbations(
    path: str | Path,
) -> tuple[AllocationPerturbation, ...]:
    dataframe = pd.read_csv(
        path,
        sep=";",
        encoding="utf-8-sig",
    )

    perturbations = []

    for row in dataframe.itertuples(
        index=False
    ):
        if row.tipo == "professor_indisponivel":
            perturbations.append(
                ProfessorUnavailable(
                    professor=row.docente.strip(),
                    meeting=Meeting(
                        day=row.dia.strip(),
                        start_time=row.inicio.strip(),
                        end_time=row.fim.strip(),
                    ),
                )
            )
        else:
            raise ValueError(
                "Tipo de perturbação "
                f"não suportado: {row.tipo}"
            )

    return tuple(perturbations)