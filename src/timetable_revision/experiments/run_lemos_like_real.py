import argparse
from pathlib import Path

import pandas as pd

from timetable_revision.domain.time_slots import (
    EXPERIMENTAL_TIME_SLOTS,
    meeting_to_string,
)
from timetable_revision.experiments.allocation_runner import (
    run_allocation_experiment_suite,
)
from timetable_revision.experiments.allocation_scenarios import (
    AllocationDisruptionScenario,
    generate_lemos_like_scenarios,
    write_lemos_like_scenarios_csv,
)


DEFAULT_DATA_DIR = Path(
    "data/sigaa_lemos_2026_2"
)

DEFAULT_RESULTS_DIR = Path(
    "results/lemos_like_2026_2"
)


def _normalize_text_column(
    dataframe: pd.DataFrame,
    column: str,
) -> None:
    dataframe[column] = (
        dataframe[column]
        .fillna("")
        .astype(str)
        .str.replace(
            r"\s+",
            " ",
            regex=True,
        )
        .str.strip()
    )


def _load_raw_data(
    data_dir: Path,
) -> tuple[
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
]:
    turmas = pd.read_csv(
        data_dir / "turmas.csv",
        sep=";",
        encoding="utf-8-sig",
    )

    encontros = pd.read_csv(
        data_dir / "encontros.csv",
        sep=";",
        encoding="utf-8-sig",
    )

    preferences = pd.read_csv(
        data_dir / "preferencias.csv",
        sep=";",
        encoding="utf-8-sig",
    )

    rooms = pd.read_csv(
        data_dir / "salas.csv",
        sep=";",
        encoding="utf-8-sig",
    )

    return (
        turmas,
        encontros,
        preferences,
        rooms,
    )


def _prepare_rooms(
    rooms: pd.DataFrame,
) -> pd.DataFrame:
    required = {
        "sala",
        "capacidade",
    }

    missing = (
        required
        - set(rooms.columns)
    )

    if missing:
        raise ValueError(
            "Colunas ausentes em salas.csv: "
            f"{sorted(missing)}"
        )

    result = rooms[
        [
            "sala",
            "capacidade",
        ]
    ].copy()

    _normalize_text_column(
        result,
        "sala",
    )

    result = result[
        result["sala"] != ""
    ].copy()

    result["capacidade"] = pd.to_numeric(
        result["capacidade"],
        errors="coerce",
    )

    result = (
        result
        .drop_duplicates(
            subset=["sala"]
        )
        .sort_values(
            "sala",
            kind="stable",
        )
        .reset_index(drop=True)
    )

    if result.empty:
        raise ValueError(
            "Nenhuma sala válida foi encontrada."
        )

    return result


def _prepare_preferences(
    preferences: pd.DataFrame,
) -> tuple[
    pd.DataFrame,
    int,
]:
    required = {
        "docente",
        "disciplina",
        "prioridade",
    }

    missing = (
        required
        - set(preferences.columns)
    )

    if missing:
        raise ValueError(
            "Colunas ausentes em "
            "preferencias.csv: "
            f"{sorted(missing)}"
        )

    result = preferences.copy()

    for column in [
        "docente",
        "disciplina",
    ]:
        _normalize_text_column(
            result,
            column,
        )

    if "disciplina_nome" in result.columns:
        _normalize_text_column(
            result,
            "disciplina_nome",
        )

    pseudo_mask = (
        result["docente"]
        .str.startswith("*")
    )

    removed_pseudo_professors = int(
        pseudo_mask.sum()
    )

    result = result[
        ~pseudo_mask
    ].copy()

    result = result[
        (
            result["docente"] != ""
        )
        & (
            result["disciplina"] != ""
        )
    ].copy()

    result = (
        result
        .drop_duplicates(
            subset=[
                "docente",
                "disciplina",
            ]
        )
        .reset_index(drop=True)
    )

    return (
        result,
        removed_pseudo_professors,
    )


def _prepare_encounters(
    encontros: pd.DataFrame,
) -> pd.DataFrame:
    required = {
        "disciplina",
        "disciplina_nome",
        "turma",
        "meeting_index",
        "docente",
        "horario",
        "sala",
        "matriculados",
        "capacidade_turma",
    }

    missing = (
        required
        - set(encontros.columns)
    )

    if missing:
        raise ValueError(
            "Colunas ausentes em "
            "encontros.csv: "
            f"{sorted(missing)}"
        )

    result = encontros[
        [
            "disciplina",
            "disciplina_nome",
            "turma",
            "meeting_index",
            "docente",
            "horario",
            "sala",
            "matriculados",
            "capacidade_turma",
        ]
    ].copy()

    for column in [
        "disciplina",
        "disciplina_nome",
        "turma",
        "docente",
        "horario",
        "sala",
    ]:
        _normalize_text_column(
            result,
            column,
        )

    result["meeting_index"] = (
        pd.to_numeric(
            result["meeting_index"],
            errors="raise",
        )
        .astype(int)
    )

    result["matriculados"] = (
        pd.to_numeric(
            result["matriculados"],
            errors="raise",
        )
        .astype(int)
    )

    result["capacidade_turma"] = (
        pd.to_numeric(
            result["capacidade_turma"],
            errors="raise",
        )
        .astype(int)
    )

    result = (
        result
        .sort_values(
            [
                "disciplina",
                "turma",
                "meeting_index",
            ],
            kind="stable",
        )
        .reset_index(drop=True)
    )

    duplicate_key = [
        "disciplina",
        "turma",
        "meeting_index",
    ]

    if result.duplicated(
        subset=duplicate_key
    ).any():
        duplicates = result[
            result.duplicated(
                subset=duplicate_key,
                keep=False,
            )
        ][duplicate_key]

        raise ValueError(
            "encontros.csv possui "
            "meeting_index duplicado:\n"
            f"{duplicates}"
        )

    return result


def _valid_time_slots() -> set[str]:
    return {
        meeting_to_string(
            meeting
        )
        for meeting
        in EXPERIMENTAL_TIME_SLOTS
    }


def _section_key_set(
    dataframe: pd.DataFrame,
) -> set[
    tuple[str, str]
]:
    return {
        (
            str(row.disciplina),
            str(row.turma),
        )
        for row in dataframe[
            [
                "disciplina",
                "turma",
            ]
        ]
        .drop_duplicates()
        .itertuples(
            index=False
        )
    }


def _filter_eligible_sections(
    encontros: pd.DataFrame,
    preferences: pd.DataFrame,
    rooms: pd.DataFrame,
) -> tuple[
    pd.DataFrame,
    pd.DataFrame,
]:
    available_rooms = set(
        rooms["sala"].tolist()
    )

    valid_times = (
        _valid_time_slots()
    )

    eligible_professor_courses = {
        (
            row.docente,
            row.disciplina,
        )
        for row in preferences[
            [
                "docente",
                "disciplina",
            ]
        ].itertuples(
            index=False
        )
    }

    diagnostics = []
    accepted_keys = []

    grouped = encontros.groupby(
        [
            "disciplina",
            "turma",
        ],
        sort=True,
    )

    for (
        course_code,
        section_code,
    ), section in grouped:
        reasons = []

        professors = (
            section["docente"]
            .drop_duplicates()
            .tolist()
        )

        if len(professors) != 1:
            reasons.append(
                "multiple_professors"
            )

        professor = (
            professors[0]
            if professors
            else ""
        )

        if (
            professor,
            course_code,
        ) not in eligible_professor_courses:
            reasons.append(
                "current_professor_not_in_preferences"
            )

        invalid_times = sorted(
            set(
                section["horario"]
            )
            - valid_times
        )

        if invalid_times:
            reasons.append(
                "time_outside_experimental_domain"
            )

        if (
            section["sala"]
            == ""
        ).any():
            reasons.append(
                "missing_room"
            )

        section_rooms = {
            room
            for room in section[
                "sala"
            ].tolist()
            if room
        }

        missing_rooms = sorted(
            section_rooms
            - available_rooms
        )

        if missing_rooms:
            reasons.append(
                "room_not_in_catalog"
            )

        if not reasons:
            accepted_keys.append(
                (
                    course_code,
                    section_code,
                )
            )

        diagnostics.append(
            {
                "disciplina":
                    course_code,
                "disciplina_nome":
                    section[
                        "disciplina_nome"
                    ].iloc[0],
                "turma":
                    section_code,
                "docente":
                    professor,
                "encontros":
                    len(section),
                "status":
                    (
                        "eligible"
                        if not reasons
                        else "excluded"
                    ),
                "reasons":
                    "|".join(
                        reasons
                    ),
                "invalid_times":
                    "|".join(
                        invalid_times
                    ),
                "missing_rooms":
                    "|".join(
                        missing_rooms
                    ),
            }
        )

    accepted_key_set = set(
        accepted_keys
    )

    mask = [
        (
            row.disciplina,
            row.turma,
        )
        in accepted_key_set
        for row
        in encontros.itertuples(
            index=False
        )
    ]

    eligible = (
        encontros[
            mask
        ]
        .copy()
        .reset_index(drop=True)
    )

    diagnostics_df = pd.DataFrame(
        diagnostics
    )

    return (
        eligible,
        diagnostics_df,
    )


def _select_pilot_sections(
    encontros: pd.DataFrame,
    max_sections: int | None,
) -> pd.DataFrame:
    sections = (
        encontros[
            [
                "disciplina",
                "turma",
            ]
        ]
        .drop_duplicates()
        .sort_values(
            [
                "disciplina",
                "turma",
            ],
            kind="stable",
        )
        .reset_index(drop=True)
    )

    if (
        max_sections is not None
        and max_sections > 0
    ):
        sections = sections.head(
            max_sections
        )

    selected_keys = {
        (
            row.disciplina,
            row.turma,
        )
        for row in sections.itertuples(
            index=False
        )
    }

    mask = [
        (
            row.disciplina,
            row.turma,
        )
        in selected_keys
        for row
        in encontros.itertuples(
            index=False
        )
    ]

    return (
        encontros[
            mask
        ]
        .copy()
        .sort_values(
            [
                "disciplina",
                "turma",
                "meeting_index",
            ],
            kind="stable",
        )
        .reset_index(drop=True)
    )


def _build_original_allocations(
    encontros: pd.DataFrame,
) -> pd.DataFrame:
    allocations = encontros[
        [
            "disciplina",
            "disciplina_nome",
            "turma",
            "meeting_index",
            "docente",
            "horario",
            "sala",
            "matriculados",
            "capacidade_turma",
        ]
    ].copy()

    allocations = allocations.rename(
        columns={
            "docente":
                "docente_atual",
            "capacidade_turma":
                "capacidade",
        }
    )

    return allocations[
        [
            "disciplina",
            "disciplina_nome",
            "turma",
            "meeting_index",
            "horario",
            "docente_atual",
            "sala",
            "matriculados",
            "capacidade",
        ]
    ]


def _single_value(
    values: pd.Series,
    label: str,
) -> object:
    unique = (
        values
        .drop_duplicates()
        .tolist()
    )

    if len(unique) != 1:
        raise ValueError(
            f"Mais de um valor de {label} "
            "na mesma turma."
        )

    return unique[0]


def _build_sigaa(
    encontros: pd.DataFrame,
) -> pd.DataFrame:
    rows = []

    grouped = encontros.groupby(
        [
            "disciplina",
            "turma",
        ],
        sort=True,
    )

    for (
        course_code,
        section_code,
    ), section in grouped:
        section = section.sort_values(
            "meeting_index",
            kind="stable",
        )

        rows.append(
            {
                "disciplina":
                    course_code,
                "disciplina_nome":
                    _single_value(
                        section[
                            "disciplina_nome"
                        ],
                        "disciplina_nome",
                    ),
                "turma":
                    section_code,
                "docente":
                    _single_value(
                        section[
                            "docente"
                        ],
                        "docente",
                    ),
                "horarios":
                    "|".join(
                        section[
                            "horario"
                        ].tolist()
                    ),
                "matriculados":
                    int(
                        _single_value(
                            section[
                                "matriculados"
                            ],
                            "matriculados",
                        )
                    ),
                "capacidade":
                    int(
                        _single_value(
                            section[
                                "capacidade_turma"
                            ],
                            "capacidade_turma",
                        )
                    ),
            }
        )

    return pd.DataFrame(
        rows,
        columns=[
            "disciplina",
            "disciplina_nome",
            "turma",
            "docente",
            "horarios",
            "matriculados",
            "capacidade",
        ],
    )


def _limit_preferences(
    preferences: pd.DataFrame,
    sigaa: pd.DataFrame,
) -> pd.DataFrame:
    courses = set(
        sigaa[
            "disciplina"
        ]
        .unique()
        .tolist()
    )

    result = preferences[
        preferences[
            "disciplina"
        ].isin(
            courses
        )
    ].copy()

    return result.reset_index(
        drop=True
    )


def _write_preparation_summary(
    output_dir: Path,
    raw_turmas: pd.DataFrame,
    raw_encontros: pd.DataFrame,
    eligible_encontros: pd.DataFrame,
    selected_encontros: pd.DataFrame,
    preferences: pd.DataFrame,
    removed_pseudo_professors: int,
    rooms: pd.DataFrame,
) -> None:
    summary = pd.DataFrame(
        [
            {
                "raw_turmas_rows":
                    len(raw_turmas),
                "raw_encounters":
                    len(raw_encontros),
                "raw_sections":
                    len(
                        _section_key_set(
                            raw_encontros
                        )
                    ),
                "eligible_encounters":
                    len(
                        eligible_encontros
                    ),
                "eligible_sections":
                    len(
                        _section_key_set(
                            eligible_encontros
                        )
                    ),
                "selected_encounters":
                    len(
                        selected_encontros
                    ),
                "selected_sections":
                    len(
                        _section_key_set(
                            selected_encontros
                        )
                    ),
                "preference_rows_used":
                    len(preferences),
                "pseudo_preference_rows_removed":
                    removed_pseudo_professors,
                "rooms":
                    len(rooms),
            }
        ]
    )

    summary.to_csv(
        output_dir
        / "preparation_summary.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )


def _write_experiment_config(
    output_dir: Path,
    max_sections: int | None,
    scenario_count: int,
    invalid_time_probability: float,
    invalid_room_probability: float,
    seed: int,
) -> None:
    config = pd.DataFrame(
        [
            {
                "seed":
                    seed,
                "max_sections":
                    (
                        "all"
                        if max_sections is None
                        else max_sections
                    ),
                "scenario_count_per_type":
                    scenario_count,
                "invalid_time_probability":
                    invalid_time_probability,
                "invalid_room_probability":
                    invalid_room_probability,
                "algorithms":
                    (
                        "kernel-reiter"
                        "|partial-meet-reiter"
                    ),
            }
        ]
    )

    config.to_csv(
        output_dir
        / "experiment_config.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )


def _scenario_statistics(
    scenarios: tuple[
        AllocationDisruptionScenario,
        ...,
    ],
) -> pd.DataFrame:
    rows = []

    for scenario in scenarios:
        perturbed_sections = {
            (
                perturbation.course_code,
                perturbation.section_code,
            )
            for perturbation
            in scenario.perturbations
        }

        rows.append(
            {
                "scenario_id":
                    scenario.scenario_id,
                "seed":
                    scenario.seed,
                "disruption_type":
                    scenario.disruption_type,
                "perturbation_count":
                    len(
                        scenario.perturbations
                    ),
                "perturbed_sections":
                    len(
                        perturbed_sections
                    ),
            }
        )

    return pd.DataFrame(
        rows
    )


def _build_result_tables(
    output_dir: Path,
    scenario_statistics: pd.DataFrame,
) -> None:
    summary_path = (
        output_dir
        / "summary.csv"
    )

    summary = pd.read_csv(
        summary_path,
        sep=";",
        encoding="utf-8-sig",
    )

    merged = summary.merge(
        scenario_statistics[
            [
                "scenario_id",
                "perturbed_sections",
            ]
        ],
        on="scenario_id",
        how="left",
        validate="many_to_one",
    )

    merged[
        "additional_changed_sections"
    ] = (
        merged[
            "changed_sections"
        ]
        - merged[
            "perturbed_sections"
        ]
    )

    merged[
        "cross_section_chain"
    ] = (
        merged[
            "additional_changed_sections"
        ]
        > 0
    )

    merged[
        "hamming_minus_perturbations"
    ] = (
        merged[
            "total_changes"
        ]
        - merged[
            "perturbation_count"
        ]
    )

    merged.to_csv(
        output_dir
        / "scenario_comparison.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    solved = merged[
        merged["status"]
        == "solved"
    ].copy()

    interesting = solved[
        (
            solved[
                "cross_section_chain"
            ]
        )
        | (
            solved[
                "hamming_minus_perturbations"
            ]
            > 0
        )
    ].copy()

    interesting = (
        interesting
        .sort_values(
            [
                "cross_section_chain",
                "additional_changed_sections",
                "hamming_minus_perturbations",
                "total_changes",
                "runtime_seconds",
            ],
            ascending=[
                False,
                False,
                False,
                False,
                True,
            ],
            kind="stable",
        )
    )

    interesting.to_csv(
        output_dir
        / "interesting_chains.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    cross_section = solved[
        solved[
            "cross_section_chain"
        ]
    ].copy()

    cross_section.to_csv(
        output_dir
        / "cross_section_chains.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    algorithm_rows = []

    for algorithm in sorted(
        merged[
            "algorithm"
        ].unique()
    ):
        algorithm_data = merged[
            merged["algorithm"]
            == algorithm
        ]

        algorithm_solved = (
            algorithm_data[
                algorithm_data[
                    "status"
                ]
                == "solved"
            ]
        )

        cross_chain_data = (
            algorithm_solved[
                algorithm_solved[
                    "cross_section_chain"
                ]
            ]
        )

        algorithm_rows.append(
            {
                "algorithm":
                    algorithm,
                "runs":
                    len(
                        algorithm_data
                    ),
                "solved":
                    len(
                        algorithm_solved
                    ),
                "errors":
                    int(
                        (
                            algorithm_data[
                                "status"
                            ]
                            != "solved"
                        ).sum()
                    ),
                "mean_runtime_seconds":
                    (
                        algorithm_solved[
                            "runtime_seconds"
                        ].mean()
                        if not
                        algorithm_solved.empty
                        else None
                    ),
                "median_runtime_seconds":
                    (
                        algorithm_solved[
                            "runtime_seconds"
                        ].median()
                        if not
                        algorithm_solved.empty
                        else None
                    ),
                "mean_perturbation_count":
                    (
                        algorithm_solved[
                            "perturbation_count"
                        ].mean()
                        if not
                        algorithm_solved.empty
                        else None
                    ),
                "mean_total_changes":
                    (
                        algorithm_solved[
                            "total_changes"
                        ].mean()
                        if not
                        algorithm_solved.empty
                        else None
                    ),
                "mean_hamming_per_perturbation":
                    (
                        algorithm_solved[
                            "hamming_per_perturbation"
                        ].mean()
                        if not
                        algorithm_solved.empty
                        else None
                    ),
                "max_total_changes":
                    (
                        algorithm_solved[
                            "total_changes"
                        ].max()
                        if not
                        algorithm_solved.empty
                        else None
                    ),
                "cross_section_chain_scenarios":
                    len(
                        cross_chain_data
                    ),
                "max_additional_changed_sections":
                    (
                        algorithm_solved[
                            "additional_changed_sections"
                        ].max()
                        if not
                        algorithm_solved.empty
                        else None
                    ),
            }
        )

    algorithm_summary = pd.DataFrame(
        algorithm_rows
    )

    algorithm_summary.to_csv(
        output_dir
        / "algorithm_summary.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )


def run_real_experiment(
    data_dir: Path,
    output_dir: Path,
    max_sections: int | None,
    scenario_count: int,
    invalid_time_probability: float,
    invalid_room_probability: float,
    seed: int,
) -> None:
    (
        raw_turmas,
        raw_encontros,
        raw_preferences,
        raw_rooms,
    ) = _load_raw_data(
        data_dir
    )

    rooms = _prepare_rooms(
        raw_rooms
    )

    (
        preferences,
        removed_pseudo_professors,
    ) = _prepare_preferences(
        raw_preferences
    )

    encontros = _prepare_encounters(
        raw_encontros
    )

    (
        eligible_encontros,
        diagnostics,
    ) = _filter_eligible_sections(
        encontros=encontros,
        preferences=preferences,
        rooms=rooms,
    )

    if eligible_encontros.empty:
        raise ValueError(
            "Nenhuma turma elegível restou "
            "após as validações."
        )

    selected_encontros = (
        _select_pilot_sections(
            eligible_encontros,
            max_sections,
        )
    )

    if selected_encontros.empty:
        raise ValueError(
            "Nenhuma turma selecionada "
            "para o experimento."
        )

    sigaa = _build_sigaa(
        selected_encontros
    )

    original_allocations = (
        _build_original_allocations(
            selected_encontros
        )
    )

    experiment_preferences = (
        _limit_preferences(
            preferences,
            sigaa,
        )
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    diagnostics.to_csv(
        output_dir
        / "section_eligibility.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    sigaa.to_csv(
        output_dir
        / "input_sigaa.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    original_allocations.to_csv(
        output_dir
        / "input_allocations.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    experiment_preferences.to_csv(
        output_dir
        / "input_preferences.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    rooms.to_csv(
        output_dir
        / "input_rooms.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    _write_preparation_summary(
        output_dir=output_dir,
        raw_turmas=raw_turmas,
        raw_encontros=encontros,
        eligible_encontros=(
            eligible_encontros
        ),
        selected_encontros=(
            selected_encontros
        ),
        preferences=(
            experiment_preferences
        ),
        removed_pseudo_professors=(
            removed_pseudo_professors
        ),
        rooms=rooms,
    )

    _write_experiment_config(
        output_dir=output_dir,
        max_sections=max_sections,
        scenario_count=scenario_count,
        invalid_time_probability=(
            invalid_time_probability
        ),
        invalid_room_probability=(
            invalid_room_probability
        ),
        seed=seed,
    )

    scenarios = (
        generate_lemos_like_scenarios(
            allocations=(
                original_allocations
            ),
            scenario_count=(
                scenario_count
            ),
            seed=seed,
            invalid_time_probability=(
                invalid_time_probability
            ),
            invalid_room_probability=(
                invalid_room_probability
            ),
        )
    )

    write_lemos_like_scenarios_csv(
        scenarios,
        output_dir
        / "scenarios.csv",
    )

    scenario_stats = (
        _scenario_statistics(
            scenarios
        )
    )

    scenario_stats.to_csv(
        output_dir
        / "scenario_statistics.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    print()
    print(
        "Instância experimental preparada."
    )
    print(
        "Turmas elegíveis disponíveis:",
        len(
            _section_key_set(
                eligible_encontros
            )
        ),
    )
    print(
        "Turmas selecionadas:",
        len(sigaa),
    )
    print(
        "Encontros selecionados:",
        len(
            original_allocations
        ),
    )
    print(
        "Professores candidatos:",
        experiment_preferences[
            "docente"
        ].nunique(),
    )
    print(
        "Salas:",
        len(rooms),
    )
    print(
        "Cenários por tipo:",
        scenario_count,
    )
    print(
        "Total de cenários:",
        len(scenarios),
    )
    print(
        "Probabilidade InvalidTime:",
        invalid_time_probability,
    )
    print(
        "Probabilidade InvalidRoom:",
        invalid_room_probability,
    )

    print()
    print(
        "Perturbações geradas por cenário:"
    )

    for row in scenario_stats.itertuples(
        index=False
    ):
        print(
            f"  {row.scenario_id} | "
            f"{row.disruption_type} | "
            f"perturbações="
            f"{row.perturbation_count} | "
            f"turmas diretamente atingidas="
            f"{row.perturbed_sections}"
        )

    print()

    results = (
        run_allocation_experiment_suite(
            sigaa=sigaa,
            preferences=(
                experiment_preferences
            ),
            rooms=rooms,
            original_allocations=(
                original_allocations
            ),
            scenarios=scenarios,
            output_dir=output_dir,
        )
    )

    _build_result_tables(
        output_dir=output_dir,
        scenario_statistics=(
            scenario_stats
        ),
    )

    solved = [
        result
        for result in results
        if result.status == "solved"
    ]

    errors = [
        result
        for result in results
        if result.status != "solved"
    ]

    comparison = pd.read_csv(
        output_dir
        / "scenario_comparison.csv",
        sep=";",
        encoding="utf-8-sig",
    )

    cross_section_chains = (
        comparison[
            (
                comparison["status"]
                == "solved"
            )
            & (
                comparison[
                    "cross_section_chain"
                ]
                == True
            )
        ]
    )

    print()
    print(
        "Execução concluída."
    )
    print(
        "Execuções resolvidas:",
        len(solved),
    )
    print(
        "Execuções com erro:",
        len(errors),
    )
    print(
        "Cadeias entre turmas:",
        len(
            cross_section_chains
        ),
    )
    print()
    print(
        "Resultados salvos em:",
        output_dir,
    )

    if not cross_section_chains.empty:
        print()
        print(
            "Cadeias entre turmas encontradas:"
        )

        ordered = (
            cross_section_chains
            .sort_values(
                [
                    "additional_changed_sections",
                    "total_changes",
                ],
                ascending=[
                    False,
                    False,
                ],
                kind="stable",
            )
        )

        for row in ordered.head(
            10
        ).itertuples(
            index=False
        ):
            print(
                f"  {row.scenario_id} | "
                f"{row.algorithm} | "
                f"perturbações="
                f"{row.perturbation_count} | "
                f"HD={row.total_changes} | "
                f"turmas perturbadas="
                f"{row.perturbed_sections} | "
                f"turmas alteradas="
                f"{row.changed_sections} | "
                f"turmas adicionais="
                f"{row.additional_changed_sections} | "
                f"{row.runtime_seconds:.3f}s"
            )


def _probability_label(
    probability: float,
) -> str:
    return (
        str(probability)
        .replace(".", "_")
    )


def _parse_args():
    parser = argparse.ArgumentParser(
        description=(
            "Executa a bateria Lemos-like "
            "sobre os dados reais UFC 2026.2."
        )
    )

    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
    )

    parser.add_argument(
        "--max-sections",
        type=int,
        default=12,
        help=(
            "Número máximo de turmas. "
            "Use 0 para utilizar todas as "
            "turmas elegíveis."
        ),
    )

    parser.add_argument(
        "--scenario-count",
        type=int,
        default=3,
        help=(
            "Número de cenários gerados "
            "para cada tipo de disrupção."
        ),
    )

    parser.add_argument(
        "--invalid-time-probability",
        type=float,
        default=0.21,
    )

    parser.add_argument(
        "--invalid-room-probability",
        type=float,
        default=0.25,
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=2026,
    )

    return parser.parse_args()


def main():
    args = _parse_args()

    max_sections = (
        None
        if args.max_sections == 0
        else args.max_sections
    )

    if args.output_dir is None:
        section_label = (
            "all"
            if max_sections is None
            else str(max_sections)
        )

        time_label = (
            _probability_label(
                args.invalid_time_probability
            )
        )

        room_label = (
            _probability_label(
                args.invalid_room_probability
            )
        )

        output_dir = (
            DEFAULT_RESULTS_DIR
            / (
                f"seed_{args.seed}"
                f"_n_{section_label}"
                f"_s_{args.scenario_count}"
                f"_pt_{time_label}"
                f"_pr_{room_label}"
            )
        )
    else:
        output_dir = (
            args.output_dir
        )

    run_real_experiment(
        data_dir=args.data_dir,
        output_dir=output_dir,
        max_sections=max_sections,
        scenario_count=(
            args.scenario_count
        ),
        invalid_time_probability=(
            args.invalid_time_probability
        ),
        invalid_room_probability=(
            args.invalid_room_probability
        ),
        seed=args.seed,
    )


if __name__ == "__main__":
    main()