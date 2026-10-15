from pathlib import Path

import pandas as pd

from timetable_revision.io.professor_preferences_loader import (
    load_professor_preferences,
)


DATA_FILE = Path(
    "data/sigaa/preferencias.csv"
)


def test_loads_professor_preferences():
    preferences = load_professor_preferences(
        DATA_FILE
    )

    assert isinstance(
        preferences,
        pd.DataFrame,
    )

    assert list(preferences.columns) == [
        "docente",
        "disciplina",
        "prioridade",
    ]

    assert len(preferences) == 4

    first = preferences.iloc[0]

    assert (
        first["docente"]
        == "RENAN GOMES VIEIRA"
    )
    assert first["disciplina"] == "QXD0176"
    assert first["prioridade"] == 1