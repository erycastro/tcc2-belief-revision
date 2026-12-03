"""Persistencia e leitura dos arquivos experimentais."""

import json
from pathlib import Path
import pandas as pd


def atomic_json(path: Path, data) -> None:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary = path.with_suffix(
        path.suffix + ".tmp"
    )

    temporary.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    temporary.replace(path)


def atomic_csv(path: Path, dataframe: pd.DataFrame) -> None:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary = path.with_suffix(
        path.suffix + ".tmp"
    )

    dataframe.to_csv(
        temporary,
        sep=";",
        index=False,
        encoding="utf-8-sig",
    )

    temporary.replace(path)


def load_json(path: Path):
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )


def read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(
        path,
        sep=";",
        encoding="utf-8-sig",
        dtype={
            "disciplina": str,
            "turma": str,
        },
    )
