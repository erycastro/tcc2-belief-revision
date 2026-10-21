import random

import pandas as pd

from timetable_revision.domain.allocation_perturbations import (
    InvalidTime,
)
from timetable_revision.domain.sigaa import Meeting


def _parse_meeting(
    value: str,
) -> Meeting:
    day, time_range = value.split(
        " ",
        1,
    )

    start_time, end_time = (
        time_range.split(
            "-",
            1,
        )
    )

    return Meeting(
        day=day.strip(),
        start_time=start_time.strip(),
        end_time=end_time.strip(),
    )


def generate_invalid_time_scenario(
    allocations: pd.DataFrame,
    perturbation_count: int,
    seed: int,
) -> tuple[InvalidTime, ...]:
    if perturbation_count < 1:
        raise ValueError(
            "perturbation_count deve ser "
            "maior ou igual a 1."
        )

    possibilities = (
        allocations[
            [
                "disciplina",
                "turma",
                "horario",
            ]
        ]
        .drop_duplicates()
        .reset_index(
            drop=True
        )
    )

    if (
        perturbation_count
        > len(possibilities)
    ):
        raise ValueError(
            "Número de perturbações maior "
            "que o número de horários "
            "originais disponíveis."
        )

    rng = random.Random(seed)

    selected_indices = rng.sample(
        range(len(possibilities)),
        perturbation_count,
    )

    perturbations = []

    for index in selected_indices:
        row = possibilities.iloc[
            index
        ]

        perturbations.append(
            InvalidTime(
                course_code=(
                    row["disciplina"]
                ),
                section_code=(
                    row["turma"]
                ),
                meeting=_parse_meeting(
                    row["horario"]
                ),
            )
        )

    return tuple(
        perturbations
    )