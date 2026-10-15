from collections import Counter
from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class HammingDistanceResult:
    professor_changes: int
    time_changes: int
    total: int
    normalized: float
    total_decisions: int


def _parse_meetings(
    horarios: str,
) -> Counter[str]:
    """
    Converte a representação SIGAA:

        SEG 08:00-10:00|TER 08:00-10:00

    em um multiconjunto de encontros.

    Counter é usado em vez de set para que a definição
    continue correta mesmo se, por algum motivo, houver
    encontros repetidos.
    """

    if not isinstance(horarios, str):
        raise ValueError(
            "A coluna 'horarios' deve conter strings."
        )

    meetings = [
        meeting.strip()
        for meeting in horarios.split("|")
        if meeting.strip()
    ]

    if not meetings:
        raise ValueError(
            "Uma turma deve possuir pelo menos um horário."
        )

    return Counter(meetings)


def semantic_hamming_distance(
    original: pd.DataFrame,
    revised: pd.DataFrame,
) -> HammingDistanceResult:
    """
    Calcula a distância de Hamming semântica entre
    duas soluções de alocação no formato SIGAA.

    Dimensões consideradas:

    1. professor:
       +1 para cada turma cujo professor mudou;

    2. horário:
       +1 para cada encontro original que foi
       substituído por outro horário.

    A quantidade de encontros de cada turma deve
    permanecer constante entre as duas soluções.

    A métrica é independente da codificação SAT e
    da quantidade de crenças usada internamente.
    """

    required_columns = {
        "disciplina",
        "turma",
        "docente",
        "horarios",
    }

    missing_original = (
        required_columns
        - set(original.columns)
    )

    if missing_original:
        raise ValueError(
            "Colunas ausentes na solução original: "
            f"{sorted(missing_original)}"
        )

    missing_revised = (
        required_columns
        - set(revised.columns)
    )

    if missing_revised:
        raise ValueError(
            "Colunas ausentes na solução revisada: "
            f"{sorted(missing_revised)}"
        )

    key_columns = [
        "disciplina",
        "turma",
    ]

    original_rows = (
        original[
            key_columns
            + [
                "docente",
                "horarios",
            ]
        ]
        .copy()
    )

    revised_rows = (
        revised[
            key_columns
            + [
                "docente",
                "horarios",
            ]
        ]
        .copy()
    )

    if original_rows.duplicated(
        subset=key_columns
    ).any():
        raise ValueError(
            "A solução original possui turmas duplicadas."
        )

    if revised_rows.duplicated(
        subset=key_columns
    ).any():
        raise ValueError(
            "A solução revisada possui turmas duplicadas."
        )

    original_keys = set(
        map(
            tuple,
            original_rows[
                key_columns
            ].itertuples(
                index=False,
                name=None,
            ),
        )
    )

    revised_keys = set(
        map(
            tuple,
            revised_rows[
                key_columns
            ].itertuples(
                index=False,
                name=None,
            ),
        )
    )

    if original_keys != revised_keys:
        raise ValueError(
            "As soluções original e revisada devem "
            "possuir exatamente as mesmas turmas."
        )

    merged = original_rows.merge(
        revised_rows,
        on=key_columns,
        how="inner",
        suffixes=(
            "_original",
            "_revisado",
        ),
        validate="one_to_one",
    )

    professor_changes = 0
    time_changes = 0
    total_meetings = 0

    for row in merged.itertuples(
        index=False
    ):
        if (
            row.docente_original
            != row.docente_revisado
        ):
            professor_changes += 1

        original_meetings = (
            _parse_meetings(
                row.horarios_original
            )
        )

        revised_meetings = (
            _parse_meetings(
                row.horarios_revisado
            )
        )

        original_count = sum(
            original_meetings.values()
        )

        revised_count = sum(
            revised_meetings.values()
        )

        if (
            original_count
            != revised_count
        ):
            raise ValueError(
                "A quantidade de encontros de uma "
                "turma não pode mudar ao calcular "
                "a HD atual. "
                f"Turma: {row.disciplina}/"
                f"{row.turma}"
            )

        preserved_meetings = sum(
            (
                original_meetings
                & revised_meetings
            ).values()
        )

        time_changes += (
            original_count
            - preserved_meetings
        )

        total_meetings += (
            original_count
        )

    total = (
        professor_changes
        + time_changes
    )

    total_decisions = (
        len(merged)
        + total_meetings
    )

    normalized = (
        total / total_decisions
        if total_decisions > 0
        else 0.0
    )

    return HammingDistanceResult(
        professor_changes=(
            professor_changes
        ),
        time_changes=time_changes,
        total=total,
        normalized=normalized,
        total_decisions=(
            total_decisions
        ),
    )