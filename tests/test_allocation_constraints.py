from pathlib import Path

import pandas as pd

from timetable_revision.domain.sigaa import (
    Meeting,
)
from timetable_revision.encoding.allocation_constraints import (
    AllocationHardConstraintEncoder,
)
from timetable_revision.encoding.allocation_variables import (
    AllocationAtom,
    AllocationVariableMap,
)
from timetable_revision.io.professor_preferences_loader import (
    load_professor_preferences,
)
from timetable_revision.io.sigaa_dataframe import (
    build_allocation_candidates,
    explode_sigaa_allocations,
    load_sigaa_dataframe,
)


SIGAA_FILE = Path(
    "data/sigaa/turmas.csv"
)

PREFERENCES_FILE = Path(
    "data/sigaa/preferencias.csv"
)


def _build_current_problem():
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

    clauses = AllocationHardConstraintEncoder(
        candidates,
        variable_map,
    ).encode()

    return variable_map, clauses


def test_exactly_one_professor_per_meeting():
    variable_map, clauses = (
        _build_current_problem()
    )

    meeting = Meeting(
        day="QUI",
        start_time="10:00",
        end_time="12:00",
    )

    renan = variable_map.get_variable(
        AllocationAtom(
            course_code="QXD0176",
            section_code="01A",
            meeting=meeting,
            professor="RENAN GOMES VIEIRA",
        )
    )

    atilio = variable_map.get_variable(
        AllocationAtom(
            course_code="QXD0176",
            section_code="01A",
            meeting=meeting,
            professor="ATILIO GOMES LUIZ",
        )
    )

    assert any(
        set(clause) == {renan, atilio}
        for clause in clauses
    )

    assert [-renan, -atilio] in clauses


def test_same_professor_is_used_in_all_section_meetings():
    variable_map, clauses = (
        _build_current_problem()
    )

    thursday = variable_map.get_variable(
        AllocationAtom(
            course_code="QXD0176",
            section_code="01A",
            meeting=Meeting(
                "QUI",
                "10:00",
                "12:00",
            ),
            professor="RENAN GOMES VIEIRA",
        )
    )

    friday = variable_map.get_variable(
        AllocationAtom(
            course_code="QXD0176",
            section_code="01A",
            meeting=Meeting(
                "SEX",
                "10:00",
                "12:00",
            ),
            professor="RENAN GOMES VIEIRA",
        )
    )

    assert [-thursday, friday] in clauses
    assert [-friday, thursday] in clauses


def test_professor_cannot_teach_two_sections_at_same_time():
    candidates = pd.DataFrame(
        [
            {
                "disciplina": "QXD0001",
                "turma": "01A",
                "horario": "SEG 08:00-10:00",
                "docente_atual": "PROFESSOR A",
                "docente_candidato": "PROFESSOR A",
                "prioridade": 1,
                "matriculados": 20,
                "capacidade": 30,
            },
            {
                "disciplina": "QXD0002",
                "turma": "01A",
                "horario": "SEG 08:00-10:00",
                "docente_atual": "PROFESSOR B",
                "docente_candidato": "PROFESSOR A",
                "prioridade": 1,
                "matriculados": 20,
                "capacidade": 30,
            },
        ]
    )

    variable_map = AllocationVariableMap(
        candidates
    )

    clauses = AllocationHardConstraintEncoder(
        candidates,
        variable_map,
    ).encode()

    first = variable_map.get_variable(
        AllocationAtom(
            "QXD0001",
            "01A",
            Meeting(
                "SEG",
                "08:00",
                "10:00",
            ),
            "PROFESSOR A",
        )
    )

    second = variable_map.get_variable(
        AllocationAtom(
            "QXD0002",
            "01A",
            Meeting(
                "SEG",
                "08:00",
                "10:00",
            ),
            "PROFESSOR A",
        )
    )

    assert [-first, -second] in clauses