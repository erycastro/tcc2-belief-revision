
"""Filtro opcional de proximidade temporal para decisoes de horario."""

from datetime import datetime

import pandas as pd

from timetable_revision.io.sigaa_dataframe import (
    add_meeting_indices,
)


_KEYS = ("disciplina", "turma", "meeting_index")


def _slot_parts(value: str) -> tuple[str, int, int]:
    """Retorna dia, inicio em minutos e duracao em minutos."""

    parts = str(value).strip().split()

    if len(parts) != 2 or "-" not in parts[1]:
        raise ValueError(f"Horario invalido: {value!r}")

    day, interval = parts
    start_text, end_text = interval.split("-", maxsplit=1)

    def minutes(text: str) -> int:
        try:
            parsed = datetime.strptime(
                text.strip(),
                "%H:%M",
            )
        except ValueError as error:
            raise ValueError(
                f"Horario invalido: {value!r}"
            ) from error

        return parsed.hour * 60 + parsed.minute

    start = minutes(start_text)
    end = minutes(end_text)

    if end <= start:
        raise ValueError(
            f"Duracao invalida: {value!r}"
        )

    return day, start, end - start


def filter_time_candidates_by_window(
    allocations: pd.DataFrame,
    time_candidates: pd.DataFrame,
    max_shift_minutes: int | None = None,
) -> pd.DataFrame:
    """Filtra horarios de cada encontro pela proximidade temporal.

    Regras:
    - mesmo dia da alocacao original;
    - mesma duracao;
    - deslocamento do inicio <= max_shift_minutes;
    - horario original obrigatoriamente preservado.

    max_shift_minutes=None desativa o filtro.
    """

    if max_shift_minutes is None:
        return time_candidates.copy()

    if (
        not isinstance(max_shift_minutes, int)
        or max_shift_minutes < 0
    ):
        raise ValueError(
            "max_shift_minutes deve ser inteiro "
            "nao negativo ou None."
        )

    original = add_meeting_indices(allocations)

    required_original = set(_KEYS) | {"horario"}
    required_candidate = set(_KEYS) | {
        "horario_candidato"
    }

    missing_original = (
        required_original - set(original.columns)
    )

    missing_candidate = (
        required_candidate - set(time_candidates.columns)
    )

    if missing_original:
        raise ValueError(
            "Colunas ausentes nas alocacoes: "
            f"{sorted(missing_original)}"
        )

    if missing_candidate:
        raise ValueError(
            "Colunas ausentes nos candidatos: "
            f"{sorted(missing_candidate)}"
        )

    if original.duplicated(list(_KEYS)).any():
        raise ValueError(
            "Encontros originais duplicados."
        )

    references = {
        tuple(row[key] for key in _KEYS):
            str(row["horario"])
        for _, row in original.iterrows()
    }

    parsed_originals = {
        key: _slot_parts(value)
        for key, value in references.items()
    }

    selected = []
    retained_originals = set()

    for _, row in time_candidates.iterrows():
        key = tuple(
            row[field]
            for field in _KEYS
        )

        if key not in references:
            raise ValueError(
                f"Candidato sem encontro original: {key!r}"
            )

        candidate = str(
            row["horario_candidato"]
        )

        day, start, duration = _slot_parts(
            candidate
        )

        (
            original_day,
            original_start,
            original_duration,
        ) = parsed_originals[key]

        keep = (
            day == original_day
            and duration == original_duration
            and abs(start - original_start)
            <= max_shift_minutes
        )

        selected.append(keep)

        if (
            keep
            and candidate == references[key]
        ):
            retained_originals.add(key)

    missing = (
        set(references) - retained_originals
    )

    if missing:
        raise ValueError(
            "Horario original ausente do dominio "
            "filtrado para: "
            f"{sorted(missing, key=str)!r}"
        )

    return time_candidates.loc[selected].copy()
