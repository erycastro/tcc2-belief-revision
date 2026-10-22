import pandas as pd
import pytest

from timetable_revision.domain.allocation_perturbations import (
    InvalidTime,
    ProfessorUnavailable,
    InvalidRoom,
)
from timetable_revision.domain.sigaa import (
    Meeting,
)
from timetable_revision.encoding.allocation_perturbations import (
    AllocationDecisionPerturbationEncoder,
)
from timetable_revision.encoding.allocation_variables import (
    AllocationDecisionVariableMap,
    ProfessorAtom,
    TimeAtom,
    RoomAtom,
)
from timetable_revision.io.sigaa_dataframe import (
    build_professor_decision_candidates,
    build_time_decision_candidates,
)


def _build():
    allocations = pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "horario": "QUI 10:00-12:00",
                "docente_atual": "RENAN",
                "matriculados": 33,
                "capacidade": 40,
            },
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "horario": "SEX 10:00-12:00",
                "docente_atual": "RENAN",
                "matriculados": 33,
                "capacidade": 40,
            },
        ]
    )

    preferences = pd.DataFrame(
        [
            {
                "docente": "RENAN",
                "disciplina": "QXD0176",
                "prioridade": 1,
            },
            {
                "docente": "LIVIA",
                "disciplina": "QXD0176",
                "prioridade": 2,
            },
        ]
    )

    professor_candidates = (
        build_professor_decision_candidates(
            allocations,
            preferences,
        )
    )

    time_candidates = (
        build_time_decision_candidates(
            allocations
        )
    )

    variable_map = (
        AllocationDecisionVariableMap(
            professor_candidates,
            time_candidates,
        )
    )

    encoder = (
        AllocationDecisionPerturbationEncoder(
            variable_map
        )
    )

    return variable_map, encoder


def test_invalid_time_forbids_time_for_all_occurrences():
    variable_map, encoder = _build()

    meeting = Meeting(
        day="QUI",
        start_time="10:00",
        end_time="12:00",
    )

    perturbation = InvalidTime(
        course_code="QXD0176",
        section_code="01A",
        meeting=meeting,
    )

    clauses = encoder.encode(
        perturbation
    )

    first_occurrence = (
        variable_map.get_variable(
            TimeAtom(
                course_code="QXD0176",
                section_code="01A",
                meeting_index=0,
                meeting=meeting,
            )
        )
    )

    second_occurrence = (
        variable_map.get_variable(
            TimeAtom(
                course_code="QXD0176",
                section_code="01A",
                meeting_index=1,
                meeting=meeting,
            )
        )
    )

    assert [
        -first_occurrence
    ] in clauses

    assert [
        -second_occurrence
    ] in clauses

    assert len(clauses) == 2



def test_friday_evening_can_be_invalidated():
    variable_map, encoder = _build()

    friday_evening = Meeting(
        day="SEX",
        start_time="18:00",
        end_time="20:00",
    )

    perturbation = InvalidTime(
        course_code="QXD0176",
        section_code="01A",
        meeting=friday_evening,
    )

    clauses = encoder.encode(
        perturbation
    )

    first_occurrence = (
        variable_map.get_variable(
            TimeAtom(
                course_code="QXD0176",
                section_code="01A",
                meeting_index=0,
                meeting=friday_evening,
            )
        )
    )

    second_occurrence = (
        variable_map.get_variable(
            TimeAtom(
                course_code="QXD0176",
                section_code="01A",
                meeting_index=1,
                meeting=friday_evening,
            )
        )
    )

    assert [
        -first_occurrence
    ] in clauses

    assert [
        -second_occurrence
    ] in clauses

    assert len(clauses) == 2


def test_invalid_time_rejects_unknown_section():
    _, encoder = _build()

    perturbation = InvalidTime(
        course_code="QXD9999",
        section_code="99A",
        meeting=Meeting(
            day="QUI",
            start_time="10:00",
            end_time="12:00",
        ),
    )

    with pytest.raises(
        ValueError,
        match="não pertence ao domínio",
    ):
        encoder.encode(
            perturbation
        )

def test_professor_unavailable_forbids_professor_at_target_time():
    variable_map, encoder = _build()

    meeting = Meeting(
        day="QUI",
        start_time="10:00",
        end_time="12:00",
    )

    perturbation = ProfessorUnavailable(
        professor="RENAN",
        meeting=meeting,
    )

    clauses = encoder.encode(
        perturbation
    )

    professor = (
        variable_map.get_variable(
            ProfessorAtom(
                course_code="QXD0176",
                section_code="01A",
                professor="RENAN",
            )
        )
    )

    first_time = (
        variable_map.get_variable(
            TimeAtom(
                course_code="QXD0176",
                section_code="01A",
                meeting_index=0,
                meeting=meeting,
            )
        )
    )

    assert [
        -professor,
        -first_time,
    ] in clauses

def test_professor_unavailable_applies_to_all_occurrences():
    variable_map, encoder = _build()

    meeting = Meeting(
        day="QUI",
        start_time="10:00",
        end_time="12:00",
    )

    perturbation = ProfessorUnavailable(
        professor="RENAN",
        meeting=meeting,
    )

    clauses = encoder.encode(
        perturbation
    )

    professor = (
        variable_map.get_variable(
            ProfessorAtom(
                course_code="QXD0176",
                section_code="01A",
                professor="RENAN",
            )
        )
    )

    for meeting_index in (0, 1):
        time_variable = (
            variable_map.get_variable(
                TimeAtom(
                    course_code="QXD0176",
                    section_code="01A",
                    meeting_index=meeting_index,
                    meeting=meeting,
                )
            )
        )

        assert [
            -professor,
            -time_variable,
        ] in clauses


def test_professor_unavailable_does_not_affect_other_professor():
    variable_map, encoder = _build()

    meeting = Meeting(
        day="QUI",
        start_time="10:00",
        end_time="12:00",
    )

    perturbation = ProfessorUnavailable(
        professor="RENAN",
        meeting=meeting,
    )

    clauses = encoder.encode(
        perturbation
    )

    livia = (
        variable_map.get_variable(
            ProfessorAtom(
                course_code="QXD0176",
                section_code="01A",
                professor="LIVIA",
            )
        )
    )

    time_variable = (
        variable_map.get_variable(
            TimeAtom(
                course_code="QXD0176",
                section_code="01A",
                meeting_index=0,
                meeting=meeting,
            )
        )
    )

    assert [
        -livia,
        -time_variable,
    ] not in clauses

def test_invalid_room_removes_room_from_all_section_meetings():
    professor_candidates = pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "docente_candidato": "RENAN",
            }
        ]
    )

    time_candidates = pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "meeting_index": 0,
                "horario_candidato":
                    "QUI 10:00-12:00",
            },
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "meeting_index": 1,
                "horario_candidato":
                    "SEX 10:00-12:00",
            },
        ]
    )

    room_candidates = pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "meeting_index": 0,
                "sala": "SALA A",
            },
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "meeting_index": 0,
                "sala": "SALA B",
            },
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "meeting_index": 1,
                "sala": "SALA A",
            },
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "meeting_index": 1,
                "sala": "SALA B",
            },
        ]
    )

    variable_map = (
        AllocationDecisionVariableMap(
            professor_candidates,
            time_candidates,
            room_candidates,
        )
    )

    encoder = (
        AllocationDecisionPerturbationEncoder(
            variable_map
        )
    )

    clauses = encoder.encode(
        InvalidRoom(
            course_code="QXD0176",
            section_code="01A",
            room="SALA A",
        )
    )

    first_room = variable_map.get_variable(
        RoomAtom(
            course_code="QXD0176",
            section_code="01A",
            meeting_index=0,
            room="SALA A",
        )
    )

    second_room = variable_map.get_variable(
        RoomAtom(
            course_code="QXD0176",
            section_code="01A",
            meeting_index=1,
            room="SALA A",
        )
    )

    assert [-first_room] in clauses
    assert [-second_room] in clauses
    assert len(clauses) == 2

def test_invalid_room_rejects_unknown_room():
    professor_candidates = pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "docente_candidato": "RENAN",
            }
        ]
    )

    time_candidates = pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "meeting_index": 0,
                "horario_candidato":
                    "QUI 10:00-12:00",
            }
        ]
    )

    room_candidates = pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "meeting_index": 0,
                "sala": "SALA A",
            }
        ]
    )

    variable_map = (
        AllocationDecisionVariableMap(
            professor_candidates,
            time_candidates,
            room_candidates,
        )
    )

    encoder = (
        AllocationDecisionPerturbationEncoder(
            variable_map
        )
    )

    with pytest.raises(
        ValueError,
        match="InvalidRoom",
    ):
        encoder.encode(
            InvalidRoom(
                course_code="QXD0176",
                section_code="01A",
                room="SALA INEXISTENTE",
            )
        )

    