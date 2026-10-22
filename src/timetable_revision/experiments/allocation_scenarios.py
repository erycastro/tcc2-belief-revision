import csv
import random
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from timetable_revision.domain.allocation_perturbations import (
    AllocationDecisionPerturbation,
    InvalidRoom,
    InvalidTime,
)
from timetable_revision.domain.sigaa import (
    Meeting,
)


@dataclass(frozen=True)
class AllocationDecisionScenario:
    scenario_id: str
    seed: int
    perturbation: AllocationDecisionPerturbation
    meeting_index: int | None = None


@dataclass(frozen=True)
class AllocationDisruptionScenario:
    """
    Cenário experimental que pode conter várias
    perturbações simultâneas.

    Esse formato é usado para aproximar o
    protocolo experimental de Lemos et al.
    """

    scenario_id: str
    seed: int
    disruption_type: str
    perturbations: tuple[
        AllocationDecisionPerturbation,
        ...,
    ]


def _parse_meeting(
    value: str,
) -> Meeting:
    value = str(value).strip()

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


def _ensure_meeting_index(
    allocations: pd.DataFrame,
) -> pd.DataFrame:
    result = allocations.copy()

    if "meeting_index" in result.columns:
        return result

    result["meeting_index"] = (
        result.groupby(
            [
                "disciplina",
                "turma",
            ],
            sort=False,
        )
        .cumcount()
    )

    return result


def _validate_allocations(
    allocations: pd.DataFrame,
) -> None:
    required_columns = {
        "disciplina",
        "turma",
        "horario",
        "sala",
    }

    missing = (
        required_columns
        - set(allocations.columns)
    )

    if missing:
        raise ValueError(
            "Colunas ausentes para geração "
            "de cenários: "
            f"{sorted(missing)}"
        )


def _validate_probability(
    probability: float,
    name: str,
) -> None:
    if (
        probability < 0.0
        or probability > 1.0
    ):
        raise ValueError(
            f"{name} deve estar entre 0 e 1."
        )


def _build_invalid_time_candidates(
    allocations: pd.DataFrame,
) -> list[dict]:
    indexed = _ensure_meeting_index(
        allocations
    )

    candidates = (
        indexed[
            [
                "disciplina",
                "turma",
                "meeting_index",
                "horario",
            ]
        ]
        .drop_duplicates()
        .sort_values(
            [
                "disciplina",
                "turma",
                "meeting_index",
                "horario",
            ],
            kind="stable",
        )
        .to_dict(
            orient="records"
        )
    )

    return candidates


def _build_invalid_room_candidates(
    allocations: pd.DataFrame,
) -> list[dict]:
    candidates = (
        allocations[
            [
                "disciplina",
                "turma",
                "sala",
            ]
        ]
        .dropna(
            subset=["sala"]
        )
        .copy()
    )

    candidates["sala"] = (
        candidates["sala"]
        .astype(str)
        .str.strip()
    )

    candidates = candidates[
        candidates["sala"] != ""
    ]

    candidates = (
        candidates
        .drop_duplicates()
        .sort_values(
            [
                "disciplina",
                "turma",
                "sala",
            ],
            kind="stable",
        )
        .to_dict(
            orient="records"
        )
    )

    return candidates


def generate_allocation_scenarios(
    allocations: pd.DataFrame,
    invalid_time_count: int,
    invalid_room_count: int,
    seed: int,
) -> tuple[
    AllocationDecisionScenario,
    ...,
]:
    """
    Gerador simples usado nos testes e pilotos.

    Cada cenário contém exatamente uma
    perturbação.

    Mantido para compatibilidade com os
    experimentos já implementados.
    """

    _validate_allocations(
        allocations
    )

    if invalid_time_count < 0:
        raise ValueError(
            "invalid_time_count não pode "
            "ser negativo."
        )

    if invalid_room_count < 0:
        raise ValueError(
            "invalid_room_count não pode "
            "ser negativo."
        )

    time_candidates = (
        _build_invalid_time_candidates(
            allocations
        )
    )

    room_candidates = (
        _build_invalid_room_candidates(
            allocations
        )
    )

    if (
        invalid_time_count
        > len(time_candidates)
    ):
        raise ValueError(
            "Quantidade solicitada de "
            "InvalidTime é maior que o "
            "número de candidatos únicos."
        )

    if (
        invalid_room_count
        > len(room_candidates)
    ):
        raise ValueError(
            "Quantidade solicitada de "
            "InvalidRoom é maior que o "
            "número de candidatos únicos."
        )

    time_random = random.Random(
        seed
    )

    room_random = random.Random(
        seed + 1
    )

    selected_times = (
        time_random.sample(
            time_candidates,
            invalid_time_count,
        )
    )

    selected_rooms = (
        room_random.sample(
            room_candidates,
            invalid_room_count,
        )
    )

    scenarios = []

    for index, candidate in enumerate(
        selected_times,
        start=1,
    ):
        meeting = _parse_meeting(
            candidate["horario"]
        )

        scenarios.append(
            AllocationDecisionScenario(
                scenario_id=(
                    f"invalid-time-{index:03d}"
                ),
                seed=seed,
                meeting_index=int(
                    candidate[
                        "meeting_index"
                    ]
                ),
                perturbation=InvalidTime(
                    course_code=(
                        candidate[
                            "disciplina"
                        ]
                    ),
                    section_code=(
                        candidate["turma"]
                    ),
                    meeting=meeting,
                ),
            )
        )

    for index, candidate in enumerate(
        selected_rooms,
        start=1,
    ):
        scenarios.append(
            AllocationDecisionScenario(
                scenario_id=(
                    f"invalid-room-{index:03d}"
                ),
                seed=seed,
                perturbation=InvalidRoom(
                    course_code=(
                        candidate[
                            "disciplina"
                        ]
                    ),
                    section_code=(
                        candidate["turma"]
                    ),
                    room=str(
                        candidate["sala"]
                    ).strip(),
                ),
            )
        )

    return tuple(
        scenarios
    )


def _sample_invalid_times(
    candidates: list[dict],
    probability: float,
    seed: int,
) -> tuple[
    AllocationDecisionPerturbation,
    ...,
]:
    generator = random.Random(
        seed
    )

    perturbations = []

    for candidate in candidates:
        if (
            generator.random()
            >= probability
        ):
            continue

        perturbations.append(
            InvalidTime(
                course_code=(
                    candidate[
                        "disciplina"
                    ]
                ),
                section_code=(
                    candidate["turma"]
                ),
                meeting=_parse_meeting(
                    candidate["horario"]
                ),
            )
        )

    return tuple(
        perturbations
    )


def _sample_invalid_rooms(
    candidates: list[dict],
    probability: float,
    seed: int,
) -> tuple[
    AllocationDecisionPerturbation,
    ...,
]:
    generator = random.Random(
        seed
    )

    perturbations = []

    for candidate in candidates:
        if (
            generator.random()
            >= probability
        ):
            continue

        perturbations.append(
            InvalidRoom(
                course_code=(
                    candidate[
                        "disciplina"
                    ]
                ),
                section_code=(
                    candidate["turma"]
                ),
                room=str(
                    candidate["sala"]
                ).strip(),
            )
        )

    return tuple(
        perturbations
    )


def generate_lemos_like_scenarios(
    allocations: pd.DataFrame,
    scenario_count: int,
    seed: int,
    invalid_time_probability: float = 0.21,
    invalid_room_probability: float = 0.25,
) -> tuple[
    AllocationDisruptionScenario,
    ...,
]:
    """
    Gera cenários aproximando o protocolo
    experimental de Lemos et al.

    São gerados:

        scenario_count cenários InvalidTime
        +
        scenario_count cenários InvalidRoom

    Em cada cenário, cada atribuição candidata
    é invalidada independentemente segundo
    uma distribuição uniforme.

    InvalidTime:
        probabilidade padrão = 0.21

    InvalidRoom:
        probabilidade padrão = 0.25

    A adaptação ao nosso domínio é:

    - cada encontro atual é uma atribuição
      candidata a InvalidTime;

    - cada combinação única
      (disciplina, turma, sala)
      é uma atribuição candidata a InvalidRoom.

    O artigo original trabalha com classes do
    ITC-2019; portanto essa correspondência é
    uma adaptação e não uma reprodução idêntica.
    """

    _validate_allocations(
        allocations
    )

    if scenario_count <= 0:
        raise ValueError(
            "scenario_count deve ser "
            "maior que zero."
        )

    _validate_probability(
        invalid_time_probability,
        "invalid_time_probability",
    )

    _validate_probability(
        invalid_room_probability,
        "invalid_room_probability",
    )

    time_candidates = (
        _build_invalid_time_candidates(
            allocations
        )
    )

    room_candidates = (
        _build_invalid_room_candidates(
            allocations
        )
    )

    scenarios = []

    for index in range(
        1,
        scenario_count + 1,
    ):
        scenario_seed = (
            seed
            + index
        )

        perturbations = (
            _sample_invalid_times(
                candidates=time_candidates,
                probability=(
                    invalid_time_probability
                ),
                seed=scenario_seed,
            )
        )

        scenarios.append(
            AllocationDisruptionScenario(
                scenario_id=(
                    "invalid-time-"
                    f"{index:03d}"
                ),
                seed=scenario_seed,
                disruption_type=(
                    "invalid_time"
                ),
                perturbations=(
                    perturbations
                ),
            )
        )

    room_seed_offset = (
        seed
        + 100_000
    )

    for index in range(
        1,
        scenario_count + 1,
    ):
        scenario_seed = (
            room_seed_offset
            + index
        )

        perturbations = (
            _sample_invalid_rooms(
                candidates=room_candidates,
                probability=(
                    invalid_room_probability
                ),
                seed=scenario_seed,
            )
        )

        scenarios.append(
            AllocationDisruptionScenario(
                scenario_id=(
                    "invalid-room-"
                    f"{index:03d}"
                ),
                seed=scenario_seed,
                disruption_type=(
                    "invalid_room"
                ),
                perturbations=(
                    perturbations
                ),
            )
        )

    return tuple(
        scenarios
    )


def _scenario_to_row(
    scenario: AllocationDecisionScenario,
) -> dict:
    perturbation = (
        scenario.perturbation
    )

    if isinstance(
        perturbation,
        InvalidTime,
    ):
        return {
            "scenario_id":
                scenario.scenario_id,
            "seed":
                scenario.seed,
            "tipo":
                "invalid_time",
            "disciplina":
                perturbation.course_code,
            "turma":
                perturbation.section_code,
            "meeting_index":
                scenario.meeting_index,
            "dia":
                perturbation.meeting.day,
            "inicio":
                perturbation.meeting.start_time,
            "fim":
                perturbation.meeting.end_time,
            "sala":
                "",
        }

    if isinstance(
        perturbation,
        InvalidRoom,
    ):
        return {
            "scenario_id":
                scenario.scenario_id,
            "seed":
                scenario.seed,
            "tipo":
                "invalid_room",
            "disciplina":
                perturbation.course_code,
            "turma":
                perturbation.section_code,
            "meeting_index":
                "",
            "dia":
                "",
            "inicio":
                "",
            "fim":
                "",
            "sala":
                perturbation.room,
        }

    raise TypeError(
        "Tipo de perturbação não suportado "
        "na serialização de cenários."
    )


def write_allocation_scenarios_csv(
    scenarios: tuple[
        AllocationDecisionScenario,
        ...,
    ],
    path: str | Path,
) -> None:
    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    columns = [
        "scenario_id",
        "seed",
        "tipo",
        "disciplina",
        "turma",
        "meeting_index",
        "dia",
        "inicio",
        "fim",
        "sala",
    ]

    with open(
        path,
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=columns,
            delimiter=";",
        )

        writer.writeheader()

        for scenario in scenarios:
            writer.writerow(
                _scenario_to_row(
                    scenario
                )
            )


def load_allocation_scenarios_csv(
    path: str | Path,
) -> tuple[
    AllocationDecisionScenario,
    ...,
]:
    dataframe = pd.read_csv(
        path,
        sep=";",
        encoding="utf-8-sig",
        dtype={
            "scenario_id": str,
            "tipo": str,
            "disciplina": str,
            "turma": str,
        },
    )

    required_columns = {
        "scenario_id",
        "seed",
        "tipo",
        "disciplina",
        "turma",
        "meeting_index",
        "dia",
        "inicio",
        "fim",
        "sala",
    }

    missing = (
        required_columns
        - set(dataframe.columns)
    )

    if missing:
        raise ValueError(
            "Colunas ausentes no arquivo "
            "de cenários: "
            f"{sorted(missing)}"
        )

    scenarios = []

    for row in dataframe.itertuples(
        index=False
    ):
        scenario_type = (
            str(row.tipo).strip()
        )

        meeting_index = None

        if pd.notna(
            row.meeting_index
        ):
            meeting_index = int(
                row.meeting_index
            )

        if (
            scenario_type
            == "invalid_time"
        ):
            perturbation = InvalidTime(
                course_code=(
                    str(
                        row.disciplina
                    ).strip()
                ),
                section_code=(
                    str(
                        row.turma
                    ).strip()
                ),
                meeting=Meeting(
                    day=str(
                        row.dia
                    ).strip(),
                    start_time=str(
                        row.inicio
                    ).strip(),
                    end_time=str(
                        row.fim
                    ).strip(),
                ),
            )

        elif (
            scenario_type
            == "invalid_room"
        ):
            perturbation = InvalidRoom(
                course_code=(
                    str(
                        row.disciplina
                    ).strip()
                ),
                section_code=(
                    str(
                        row.turma
                    ).strip()
                ),
                room=str(
                    row.sala
                ).strip(),
            )

        else:
            raise ValueError(
                "Tipo de cenário não "
                "suportado: "
                f"{scenario_type}"
            )

        scenarios.append(
            AllocationDecisionScenario(
                scenario_id=str(
                    row.scenario_id
                ).strip(),
                seed=int(
                    row.seed
                ),
                meeting_index=(
                    meeting_index
                ),
                perturbation=(
                    perturbation
                ),
            )
        )

    return tuple(
        scenarios
    )


def _disruption_perturbation_row(
    scenario: AllocationDisruptionScenario,
    perturbation,
    perturbation_index: int,
) -> dict:
    base = {
        "scenario_id":
            scenario.scenario_id,
        "seed":
            scenario.seed,
        "disruption_type":
            scenario.disruption_type,
        "perturbation_index":
            perturbation_index,
        "disciplina":
            perturbation.course_code,
        "turma":
            perturbation.section_code,
        "dia":
            "",
        "inicio":
            "",
        "fim":
            "",
        "sala":
            "",
    }

    if isinstance(
        perturbation,
        InvalidTime,
    ):
        base["dia"] = (
            perturbation.meeting.day
        )

        base["inicio"] = (
            perturbation.meeting.start_time
        )

        base["fim"] = (
            perturbation.meeting.end_time
        )

        return base

    if isinstance(
        perturbation,
        InvalidRoom,
    ):
        base["sala"] = (
            perturbation.room
        )

        return base

    raise TypeError(
        "Perturbação não suportada."
    )


def write_lemos_like_scenarios_csv(
    scenarios: tuple[
        AllocationDisruptionScenario,
        ...,
    ],
    path: str | Path,
) -> None:
    """
    Persiste todas as perturbações de todos
    os cenários Lemos-like.

    Cada linha representa uma perturbação
    dentro de um cenário.
    """

    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    columns = [
        "scenario_id",
        "seed",
        "disruption_type",
        "perturbation_index",
        "disciplina",
        "turma",
        "dia",
        "inicio",
        "fim",
        "sala",
    ]

    rows = []

    for scenario in scenarios:
        for index, perturbation in enumerate(
            scenario.perturbations,
            start=1,
        ):
            rows.append(
                _disruption_perturbation_row(
                    scenario,
                    perturbation,
                    index,
                )
            )

        if not scenario.perturbations:
            rows.append(
                {
                    "scenario_id":
                        scenario.scenario_id,
                    "seed":
                        scenario.seed,
                    "disruption_type":
                        scenario.disruption_type,
                    "perturbation_index":
                        "",
                    "disciplina":
                        "",
                    "turma":
                        "",
                    "dia":
                        "",
                    "inicio":
                        "",
                    "fim":
                        "",
                    "sala":
                        "",
                }
            )

    pd.DataFrame(
        rows,
        columns=columns,
    ).to_csv(
        path,
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )