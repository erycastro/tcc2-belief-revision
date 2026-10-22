import argparse
from pathlib import Path

import pandas as pd


DEFAULT_RESULTS_DIR = Path(
    "results/lemos_like_2026_2/"
    "seed_2026_n_12_s_3_pt_0_21_pr_0_25"
)


def _section_key(
    course_code: str,
    section_code: str,
) -> tuple[str, str]:
    return (
        str(course_code).strip(),
        str(section_code).strip(),
    )


def _format_section_keys(
    keys: set[tuple[str, str]],
) -> str:
    return "|".join(
        f"{course}:{section}"
        for course, section
        in sorted(keys)
    )


def _load_inputs(
    results_dir: Path,
):
    allocations = pd.read_csv(
        results_dir
        / "input_allocations.csv",
        sep=";",
        encoding="utf-8-sig",
    )

    scenarios = pd.read_csv(
        results_dir
        / "scenarios.csv",
        sep=";",
        encoding="utf-8-sig",
    )

    summary = pd.read_csv(
        results_dir
        / "summary.csv",
        sep=";",
        encoding="utf-8-sig",
    )

    return (
        allocations,
        scenarios,
        summary,
    )


def _scenario_rows(
    scenarios: pd.DataFrame,
    scenario_id: str,
) -> pd.DataFrame:
    return scenarios[
        scenarios["scenario_id"]
        == scenario_id
    ].copy()


def _perturbed_sections(
    scenario_rows: pd.DataFrame,
) -> set[tuple[str, str]]:
    keys = set()

    for row in scenario_rows.itertuples(
        index=False
    ):
        if (
            pd.isna(row.disciplina)
            or pd.isna(row.turma)
        ):
            continue

        keys.add(
            _section_key(
                row.disciplina,
                row.turma,
            )
        )

    return keys


def _directly_invalidated_decisions(
    allocations: pd.DataFrame,
    scenario_rows: pd.DataFrame,
) -> set[
    tuple[str, str, str, int]
]:
    """
    Retorna as decisões originais diretamente
    invalidadas pelas perturbações.

    Chave:
        (
            tipo_decisao,
            disciplina,
            turma,
            meeting_index,
        )

    Isso evita contar um InvalidRoom de uma turma
    com dois encontros como se tivesse impacto
    direto em apenas uma decisão.
    """

    invalidated = set()

    for row in scenario_rows.itertuples(
        index=False
    ):
        if pd.isna(
            row.disciplina
        ):
            continue

        course_code = str(
            row.disciplina
        ).strip()

        section_code = str(
            row.turma
        ).strip()

        disruption_type = str(
            row.disruption_type
        ).strip()

        section = allocations[
            (
                allocations[
                    "disciplina"
                ].astype(str)
                == course_code
            )
            & (
                allocations[
                    "turma"
                ].astype(str)
                == section_code
            )
        ]

        if (
            disruption_type
            == "invalid_time"
        ):
            horario = (
                f"{str(row.dia).strip()} "
                f"{str(row.inicio).strip()}"
                "-"
                f"{str(row.fim).strip()}"
            )

            affected = section[
                section[
                    "horario"
                ].astype(str)
                == horario
            ]

            for allocation in (
                affected.itertuples(
                    index=False
                )
            ):
                invalidated.add(
                    (
                        "horario",
                        course_code,
                        section_code,
                        int(
                            allocation.meeting_index
                        ),
                    )
                )

        elif (
            disruption_type
            == "invalid_room"
        ):
            room = str(
                row.sala
            ).strip()

            affected = section[
                section[
                    "sala"
                ].astype(str)
                == room
            ]

            for allocation in (
                affected.itertuples(
                    index=False
                )
            ):
                invalidated.add(
                    (
                        "sala",
                        course_code,
                        section_code,
                        int(
                            allocation.meeting_index
                        ),
                    )
                )

        else:
            raise ValueError(
                "Tipo de disrupção "
                "desconhecido: "
                f"{disruption_type}"
            )

    return invalidated


def _changed_sections(
    results_dir: Path,
    scenario_id: str,
    algorithm: str,
) -> set[tuple[str, str]]:
    path = (
        results_dir
        / scenario_id
        / algorithm
        / "changes.csv"
    )

    if not path.exists():
        return set()

    changes = pd.read_csv(
        path,
        sep=";",
        encoding="utf-8-sig",
    )

    if changes.empty:
        return set()

    required = {
        "disciplina",
        "turma",
    }

    missing = (
        required
        - set(changes.columns)
    )

    if missing:
        raise ValueError(
            "changes.csv sem colunas "
            "necessárias: "
            f"{sorted(missing)}"
        )

    return {
        _section_key(
            row.disciplina,
            row.turma,
        )
        for row in changes[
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


def build_corrected_summary(
    results_dir: Path,
) -> pd.DataFrame:
    (
        allocations,
        scenarios,
        summary,
    ) = _load_inputs(
        results_dir
    )

    rows = []

    for result in summary.itertuples(
        index=False
    ):
        scenario_id = str(
            result.scenario_id
        )

        algorithm = str(
            result.algorithm
        )

        scenario_rows = (
            _scenario_rows(
                scenarios,
                scenario_id,
            )
        )

        perturbed = (
            _perturbed_sections(
                scenario_rows
            )
        )

        directly_invalidated = (
            _directly_invalidated_decisions(
                allocations,
                scenario_rows,
            )
        )

        changed = (
            _changed_sections(
                results_dir,
                scenario_id,
                algorithm,
            )
        )

        changed_outside = (
            changed
            - perturbed
        )

        total_changes = (
            None
            if pd.isna(
                result.total_changes
            )
            else int(
                result.total_changes
            )
        )

        direct_count = len(
            directly_invalidated
        )

        if total_changes is None:
            amplification = None
            has_amplification = False
        else:
            amplification = (
                total_changes
                - direct_count
            )

            has_amplification = (
                amplification > 0
            )

        rows.append(
            {
                "scenario_id":
                    scenario_id,
                "seed":
                    result.seed,
                "algorithm":
                    algorithm,
                "perturbation_type":
                    result.perturbation_type,
                "status":
                    result.status,
                "runtime_seconds":
                    result.runtime_seconds,

                "perturbation_count":
                    result.perturbation_count,

                "direct_invalidated_decisions":
                    direct_count,

                "total_changes":
                    total_changes,

                "amplification_decisions":
                    amplification,

                "decision_amplification":
                    has_amplification,

                "normalized_hamming_distance":
                    (
                        result
                        .normalized_hamming_distance
                    ),

                "professor_changes":
                    result.professor_changes,

                "time_changes":
                    result.time_changes,

                "room_changes":
                    result.room_changes,

                "perturbed_sections":
                    len(
                        perturbed
                    ),

                "changed_sections":
                    len(
                        changed
                    ),

                "additional_changed_sections":
                    len(
                        changed_outside
                    ),

                "cross_section_chain":
                    (
                        len(
                            changed_outside
                        )
                        > 0
                    ),

                "perturbed_section_keys":
                    _format_section_keys(
                        perturbed
                    ),

                "changed_section_keys":
                    _format_section_keys(
                        changed
                    ),

                "changed_unperturbed_sections":
                    _format_section_keys(
                        changed_outside
                    ),

                "error_message":
                    result.error_message,
            }
        )

    return pd.DataFrame(
        rows
    )


def build_algorithm_summary(
    corrected: pd.DataFrame,
) -> pd.DataFrame:
    rows = []

    for algorithm in sorted(
        corrected[
            "algorithm"
        ].unique()
    ):
        data = corrected[
            corrected["algorithm"]
            == algorithm
        ]

        solved = data[
            data["status"]
            == "solved"
        ]

        rows.append(
            {
                "algorithm":
                    algorithm,

                "runs":
                    len(data),

                "solved":
                    len(solved),

                "errors":
                    int(
                        (
                            data["status"]
                            != "solved"
                        ).sum()
                    ),

                "mean_runtime_seconds":
                    solved[
                        "runtime_seconds"
                    ].mean(),

                "median_runtime_seconds":
                    solved[
                        "runtime_seconds"
                    ].median(),

                "mean_perturbation_count":
                    solved[
                        "perturbation_count"
                    ].mean(),

                "mean_direct_invalidated_decisions":
                    solved[
                        "direct_invalidated_decisions"
                    ].mean(),

                "mean_total_changes":
                    solved[
                        "total_changes"
                    ].mean(),

                "mean_amplification_decisions":
                    solved[
                        "amplification_decisions"
                    ].mean(),

                "max_amplification_decisions":
                    solved[
                        "amplification_decisions"
                    ].max(),

                "decision_amplification_scenarios":
                    int(
                        solved[
                            "decision_amplification"
                        ].sum()
                    ),

                "cross_section_chain_scenarios":
                    int(
                        solved[
                            "cross_section_chain"
                        ].sum()
                    ),

                "max_additional_changed_sections":
                    solved[
                        "additional_changed_sections"
                    ].max(),
            }
        )

    return pd.DataFrame(
        rows
    )


def analyze(
    results_dir: Path,
) -> None:
    corrected = (
        build_corrected_summary(
            results_dir
        )
    )

    corrected.to_csv(
        results_dir
        / "corrected_scenario_comparison.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    algorithm_summary = (
        build_algorithm_summary(
            corrected
        )
    )

    algorithm_summary.to_csv(
        results_dir
        / "corrected_algorithm_summary.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    amplification = corrected[
        corrected[
            "decision_amplification"
        ]
    ].copy()

    amplification.to_csv(
        results_dir
        / "decision_amplification_cases.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    chains = corrected[
        corrected[
            "cross_section_chain"
        ]
    ].copy()

    chains.to_csv(
        results_dir
        / "true_cross_section_chains.csv",
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    print()
    print(
        "Análise corrigida concluída."
    )
    print()

    print(
        algorithm_summary.to_string(
            index=False
        )
    )

    print()

    print(
        "Cenários com amplificação "
        "de decisões:",
        len(amplification),
    )

    print(
        "Cenários com cadeia real "
        "entre turmas:",
        len(chains),
    )

    if not amplification.empty:
        print()
        print(
            "Amplificações encontradas:"
        )

        columns = [
            "scenario_id",
            "algorithm",
            "perturbation_type",
            "direct_invalidated_decisions",
            "total_changes",
            "amplification_decisions",
            "additional_changed_sections",
        ]

        print(
            amplification[
                columns
            ]
            .sort_values(
                [
                    "amplification_decisions",
                    "additional_changed_sections",
                ],
                ascending=False,
            )
            .to_string(
                index=False
            )
        )


def _parse_args():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--results-dir",
        type=Path,
        default=DEFAULT_RESULTS_DIR,
    )

    return parser.parse_args()


def main():
    args = _parse_args()

    analyze(
        args.results_dir
    )


if __name__ == "__main__":
    main()