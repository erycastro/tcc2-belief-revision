"""Leitura de cenarios experimentais salvos."""

from pathlib import Path
import pandas as pd
from timetable_revision.domain.allocation_perturbations import InvalidRoom, InvalidTime
from timetable_revision.domain.sigaa import Meeting
from timetable_revision.experiments.allocation_scenarios import AllocationDisruptionScenario


def read_saved_scenarios(
    path: Path,
) -> tuple[AllocationDisruptionScenario, ...]:
    source = pd.read_csv(
        path,
        sep=";",
        encoding="utf-8-sig",
        dtype=str,
        keep_default_na=False,
    )

    required = {
        "scenario_id",
        "seed",
        "disruption_type",
        "disciplina",
        "turma",
        "dia",
        "inicio",
        "fim",
        "sala",
    }

    missing = required - set(source.columns)

    if missing:
        raise ValueError(
            f"Colunas ausentes em scenarios.csv: {sorted(missing)}"
        )

    scenarios = []

    for scenario_id, rows in source.groupby(
        "scenario_id",
        sort=False,
    ):
        seed_values = rows["seed"].unique()
        type_values = rows["disruption_type"].unique()

        if len(seed_values) != 1 or len(type_values) != 1:
            raise ValueError(
                f"Metadados inconsistentes: {scenario_id}"
            )

        disruption_type = type_values[0]
        perturbations = []

        for row in rows.itertuples(index=False):
            if not row.disciplina:
                # Cenario registrado sem perturbacoes.
                continue

            if disruption_type == "invalid_time":
                if not (row.dia and row.inicio and row.fim):
                    raise ValueError(
                        f"Horario incompleto: {scenario_id}"
                    )

                perturbations.append(
                    InvalidTime(
                        course_code=row.disciplina,
                        section_code=row.turma,
                        meeting=Meeting(
                            day=row.dia,
                            start_time=row.inicio,
                            end_time=row.fim,
                        ),
                    )
                )

            elif disruption_type == "invalid_room":
                if not row.sala:
                    raise ValueError(
                        f"Sala ausente: {scenario_id}"
                    )

                perturbations.append(
                    InvalidRoom(
                        course_code=row.disciplina,
                        section_code=row.turma,
                        room=row.sala,
                    )
                )

            else:
                raise ValueError(
                    "Tipo nao suportado no piloto: "
                    f"{disruption_type}"
                )

        scenarios.append(
            AllocationDisruptionScenario(
                scenario_id=scenario_id,
                seed=int(seed_values[0]),
                disruption_type=disruption_type,
                perturbations=tuple(perturbations),
            )
        )

    return tuple(scenarios)
