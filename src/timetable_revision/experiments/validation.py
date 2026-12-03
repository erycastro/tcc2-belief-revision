"""Validacao das solucoes e contagem de alteracoes."""

import pandas as pd
from timetable_revision.io.sigaa_dataframe import add_meeting_indices


def _change_details(
    original: pd.DataFrame,
    revised: pd.DataFrame,
) -> pd.DataFrame:
    keys = [
        "disciplina",
        "turma",
        "meeting_index",
    ]

    if "meeting_index" not in original.columns:
        original = add_meeting_indices(original)

    before = original[
        keys + ["horario", "sala", "docente_atual"]
    ].rename(
        columns={
            "horario": "horario_antes",
            "sala": "sala_antes",
            "docente_atual": "docente_antes",
        }
    )

    after = revised[
        keys + ["horario", "sala", "docente"]
    ].rename(
        columns={
            "horario": "horario_depois",
            "sala": "sala_depois",
            "docente": "docente_depois",
        }
    )

    comparison = before.merge(
        after,
        on=keys,
        how="outer",
        indicator=True,
        validate="one_to_one",
    )

    if not comparison["_merge"].eq("both").all():
        raise AssertionError(
            "Encontros originais e revisados "
            "nao correspondem."
        )

    comparison = comparison.drop(columns="_merge")

    comparison["mudou_horario"] = (
        comparison["horario_antes"]
        != comparison["horario_depois"]
    )

    comparison["mudou_sala"] = (
        comparison["sala_antes"]
        != comparison["sala_depois"]
    )

    comparison["mudou_docente"] = (
        comparison["docente_antes"]
        != comparison["docente_depois"]
    )

    changed = comparison[
        comparison[
            [
                "mudou_horario",
                "mudou_sala",
                "mudou_docente",
            ]
        ].any(axis=1)
    ].copy()

    return (
        changed
        .sort_values(keys)
        .reset_index(drop=True)
    )


def validate_and_collect_solution(
    result,
    allocations,
    scenario,
    family,
    objective,
):
    hd = result.hamming_distance

    total = int(hd.total)
    professor_changes = int(
        hd.professor_changes
    )
    time_changes = int(hd.time_changes)
    room_changes = int(hd.room_changes)

    if total != (
        professor_changes
        + time_changes
        + room_changes
    ):
        raise AssertionError(
            "Componentes da HD inconsistentes."
        )

    if int(hd.total_decisions) != 528:
        raise AssertionError(
            "Esperadas 528 decisoes originais."
        )

    if len(result.revised_allocations) != len(
        allocations
    ):
        raise AssertionError(
            "Numero de encontros alterado."
        )

    details = _change_details(
        allocations,
        result.revised_allocations,
    )

    observed_times = int(
        details["mudou_horario"].sum()
    )

    observed_rooms = int(
        details["mudou_sala"].sum()
    )

    observed_professors = len(
        details.loc[
            details["mudou_docente"],
            ["disciplina", "turma"],
        ].drop_duplicates()
    )

    if observed_times != time_changes:
        raise AssertionError(
            "Contagem de horarios divergente."
        )

    if observed_rooms != room_changes:
        raise AssertionError(
            "Contagem de salas divergente."
        )

    if observed_professors != professor_changes:
        raise AssertionError(
            "Contagem de professores divergente."
        )

    changed_sections = len(
        details[
            ["disciplina", "turma"]
        ].drop_duplicates()
    )

    if family == "maxsat":
        if result.maxsat_optimal_cost != total:
            raise AssertionError(
                "Custo MaxSAT difere da HD."
            )

        if objective == "B":
            if (
                result.maxsat_secondary_optimal_cost
                != time_changes
            ):
                raise AssertionError(
                    "Custo secundario difere "
                    "das mudancas temporais."
                )

            expected_weighted = (
                (len(allocations) + 1) * total
                + time_changes
            )

        else:
            expected_weighted = total

            if (
                result.maxsat_secondary_optimal_cost
                is not None
            ):
                raise AssertionError(
                    "RC2 convencional possui "
                    "custo secundario inesperado."
                )

        if (
            result.maxsat_weighted_cost
            != expected_weighted
        ):
            raise AssertionError(
                "Custo ponderado divergente."
            )

    else:
        if result.maxsat_optimal_cost is not None:
            raise AssertionError(
                "Operador Reiter reportou custo MaxSAT."
            )

    metrics = {
        "total_changes": total,
        "normalized_hamming_distance": float(
            hd.normalized
        ),
        "hamming_per_perturbation": (
            total / len(scenario.perturbations)
        ),
        "professor_changes": professor_changes,
        "time_changes": time_changes,
        "room_changes": room_changes,
        "total_decisions": int(
            hd.total_decisions
        ),
        "changed_sections": changed_sections,
        "legacy_change_records": len(
            result.changes
        ),
        "maxsat_optimal_cost": (
            result.maxsat_optimal_cost
        ),
        "maxsat_secondary_optimal_cost": (
            result.maxsat_secondary_optimal_cost
        ),
        "maxsat_weighted_cost": (
            result.maxsat_weighted_cost
        ),
    }

    return metrics, details
