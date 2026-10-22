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
    room_changes: int = 0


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


def _is_room_aware(
    dataframe: pd.DataFrame,
) -> bool:
    required_room_columns = {
        "meeting_index",
        "horario",
        "sala",
    }

    return required_room_columns.issubset(
        dataframe.columns
    )


def _semantic_hamming_distance_legacy(
    original: pd.DataFrame,
    revised: pd.DataFrame,
) -> HammingDistanceResult:
    """
    Calcula a HD no formato SIGAA antigo:

        uma linha por turma
        + coluna 'horarios'

    Nesse formato não existe informação suficiente
    para calcular mudanças de sala por encontro.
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
        room_changes=0,
        total=total,
        normalized=normalized,
        total_decisions=(
            total_decisions
        ),
    )


def _semantic_hamming_distance_room_aware(
    original: pd.DataFrame,
    revised: pd.DataFrame,
) -> HammingDistanceResult:
    """
    Calcula a HD no formato por ocorrência:

        disciplina
        turma
        meeting_index
        horario
        docente
        sala

    Cada turma possui uma decisão de professor.

    Cada ocorrência possui:
        - uma decisão de horário;
        - uma decisão de sala.

    Portanto:

        HD =
            professor_changes
            + time_changes
            + room_changes
    """

    required_columns = {
        "disciplina",
        "turma",
        "meeting_index",
        "horario",
        "docente",
        "sala",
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

    occurrence_key = [
        "disciplina",
        "turma",
        "meeting_index",
    ]

    section_key = [
        "disciplina",
        "turma",
    ]

    original_rows = (
        original[
            occurrence_key
            + [
                "horario",
                "docente",
                "sala",
            ]
        ]
        .copy()
    )

    revised_rows = (
        revised[
            occurrence_key
            + [
                "horario",
                "docente",
                "sala",
            ]
        ]
        .copy()
    )

    if original_rows.duplicated(
        subset=occurrence_key
    ).any():
        raise ValueError(
            "A solução original possui ocorrências "
            "duplicadas."
        )

    if revised_rows.duplicated(
        subset=occurrence_key
    ).any():
        raise ValueError(
            "A solução revisada possui ocorrências "
            "duplicadas."
        )

    original_keys = set(
        map(
            tuple,
            original_rows[
                occurrence_key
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
                occurrence_key
            ].itertuples(
                index=False,
                name=None,
            ),
        )
    )

    if original_keys != revised_keys:
        raise ValueError(
            "As soluções original e revisada devem "
            "possuir exatamente as mesmas "
            "ocorrências."
        )

    original_professors = (
        original_rows[
            section_key
            + ["docente"]
        ]
        .drop_duplicates()
    )

    revised_professors = (
        revised_rows[
            section_key
            + ["docente"]
        ]
        .drop_duplicates()
    )

    if original_professors.duplicated(
        subset=section_key
    ).any():
        raise ValueError(
            "Uma turma da solução original possui "
            "mais de um professor."
        )

    if revised_professors.duplicated(
        subset=section_key
    ).any():
        raise ValueError(
            "Uma turma da solução revisada possui "
            "mais de um professor."
        )

    original_section_keys = set(
        map(
            tuple,
            original_professors[
                section_key
            ].itertuples(
                index=False,
                name=None,
            ),
        )
    )

    revised_section_keys = set(
        map(
            tuple,
            revised_professors[
                section_key
            ].itertuples(
                index=False,
                name=None,
            ),
        )
    )

    if (
        original_section_keys
        != revised_section_keys
    ):
        raise ValueError(
            "As soluções original e revisada devem "
            "possuir exatamente as mesmas turmas."
        )

    professors = (
        original_professors.merge(
            revised_professors,
            on=section_key,
            how="inner",
            suffixes=(
                "_original",
                "_revisado",
            ),
            validate="one_to_one",
        )
    )

    professor_changes = int(
        (
            professors["docente_original"]
            != professors["docente_revisado"]
        ).sum()
    )

    occurrences = original_rows.merge(
        revised_rows,
        on=occurrence_key,
        how="inner",
        suffixes=(
            "_original",
            "_revisado",
        ),
        validate="one_to_one",
    )

    time_changes = int(
        (
            occurrences["horario_original"]
            != occurrences["horario_revisado"]
        ).sum()
    )

    original_rooms = (
        occurrences["sala_original"]
        .astype(str)
        .str.strip()
    )

    revised_rooms = (
        occurrences["sala_revisado"]
        .astype(str)
        .str.strip()
    )

    room_changes = int(
        (
            original_rooms
            != revised_rooms
        ).sum()
    )

    total_meetings = len(
        occurrences
    )

    total_sections = len(
        professors
    )

    total = (
        professor_changes
        + time_changes
        + room_changes
    )

    # Uma decisão de professor por turma
    # + uma decisão de horário por encontro
    # + uma decisão de sala por encontro.
    total_decisions = (
        total_sections
        + total_meetings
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
        room_changes=room_changes,
        total=total,
        normalized=normalized,
        total_decisions=(
            total_decisions
        ),
    )


def semantic_hamming_distance(
    original: pd.DataFrame,
    revised: pd.DataFrame,
) -> HammingDistanceResult:
    """
    Calcula a distância de Hamming semântica entre
    duas soluções de alocação.

    Dois formatos são suportados.

    Formato legado, uma linha por turma:

        disciplina
        turma
        docente
        horarios

    Nesse formato:

        HD =
            professor_changes
            + time_changes

    Formato por ocorrência, com salas:

        disciplina
        turma
        meeting_index
        horario
        docente
        sala

    Nesse formato:

        HD =
            professor_changes
            + time_changes
            + room_changes

    A métrica é independente da codificação SAT e
    da quantidade de crenças usada internamente.
    """

    original_room_aware = (
        _is_room_aware(original)
    )

    revised_room_aware = (
        _is_room_aware(revised)
    )

    if (
        original_room_aware
        != revised_room_aware
    ):
        raise ValueError(
            "As soluções original e revisada devem "
            "estar no mesmo formato para calcular "
            "a distância de Hamming."
        )

    if original_room_aware:
        return (
            _semantic_hamming_distance_room_aware(
                original,
                revised,
            )
        )

    return (
        _semantic_hamming_distance_legacy(
            original,
            revised,
        )
    )