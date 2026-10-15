from pathlib import Path

from timetable_revision.encoding.allocation_decoder import (
    AllocationDecoder,
)
from timetable_revision.encoding.allocation_variables import (
    AllocationAtom,
    AllocationVariableMap,
)
from timetable_revision.domain.sigaa import (
    Meeting,
)
from timetable_revision.io.professor_preferences_loader import (
    load_professor_preferences,
)
from timetable_revision.io.sigaa_dataframe import (
    build_allocation_candidates,
    collapse_allocations_to_sigaa,
    explode_sigaa_allocations,
    load_sigaa_dataframe,
)


SIGAA_FILE = Path(
    "data/sigaa/turmas.csv"
)

PREFERENCES_FILE = Path(
    "data/sigaa/preferencias.csv"
)


def _build_problem():
    sigaa = load_sigaa_dataframe(
        SIGAA_FILE
    )

    allocations = explode_sigaa_allocations(
        sigaa
    )

    preferences = load_professor_preferences(
        PREFERENCES_FILE
    )

    candidates = build_allocation_candidates(
        allocations,
        preferences,
    )

    variable_map = AllocationVariableMap(
        candidates
    )

    decoder = AllocationDecoder(
        variable_map,
        candidates,
    )

    return variable_map, decoder


def test_decodes_allocation_model():
    variable_map, decoder = (
        _build_problem()
    )

    selected_variables = []

    for day in ["QUI", "SEX"]:
        variable = variable_map.get_variable(
            AllocationAtom(
                course_code="QXD0176",
                section_code="01A",
                meeting=Meeting(
                    day,
                    "10:00",
                    "12:00",
                ),
                professor=(
                    "RENAN GOMES VIEIRA"
                ),
            )
        )

        selected_variables.append(
            variable
        )

    decoded = decoder.decode(
        tuple(selected_variables)
    )

    assert len(decoded) == 2

    assert set(
        decoded["docente"]
    ) == {
        "RENAN GOMES VIEIRA"
    }


def test_collapses_allocations_back_to_sigaa():
    variable_map, decoder = (
        _build_problem()
    )

    model = []

    for day in ["QUI", "SEX"]:
        model.append(
            variable_map.get_variable(
                AllocationAtom(
                    course_code="QXD0176",
                    section_code="01A",
                    meeting=Meeting(
                        day,
                        "10:00",
                        "12:00",
                    ),
                    professor=(
                        "RENAN GOMES VIEIRA"
                    ),
                )
            )
        )

    allocations = decoder.decode(
        tuple(model)
    )

    sigaa = collapse_allocations_to_sigaa(
        allocations
    )

    assert len(sigaa) == 1

    row = sigaa.iloc[0]

    assert row["disciplina"] == "QXD0176"
    assert row["turma"] == "01A"

    assert (
        row["docente"]
        == "RENAN GOMES VIEIRA"
    )

    assert (
        row["horarios"]
        == (
            "QUI 10:00-12:00|"
            "SEX 10:00-12:00"
        )
    )