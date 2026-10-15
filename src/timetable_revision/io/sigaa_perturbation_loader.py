import csv
from pathlib import Path

from timetable_revision.domain.sigaa import Meeting
from timetable_revision.domain.sigaa_perturbations import (
    SectionTimeUnavailable,
    SigaaPerturbation,
)


def load_sigaa_perturbations(
    path: str | Path,
) -> tuple[SigaaPerturbation, ...]:
    perturbations = []

    with open(
        path,
        encoding="utf-8-sig",
        newline="",
    ) as file:
        reader = csv.DictReader(
            file,
            delimiter=";",
        )

        for row in reader:
            perturbation_type = row["tipo"].strip()

            if perturbation_type == "horario_indisponivel":
                perturbations.append(
                    SectionTimeUnavailable(
                        course_code=row["disciplina"].strip(),
                        section_code=row["turma"].strip(),
                        meeting=Meeting(
                            day=row["dia"].strip(),
                            start_time=row["inicio"].strip(),
                            end_time=row["fim"].strip(),
                        ),
                    )
                )
            else:
                raise ValueError(
                    "Tipo de perturbação não suportado: "
                    f"{perturbation_type}"
                )

    return tuple(perturbations)