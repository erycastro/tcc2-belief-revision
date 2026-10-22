import pandas as pd

from timetable_revision.domain.sigaa import (
    Meeting,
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


def _allocations() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "horario": (
                    "QUI 10:00-12:00"
                ),
                "docente_atual": "RENAN",
                "matriculados": 33,
                "capacidade": 40,
            },
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "horario": (
                    "SEX 10:00-12:00"
                ),
                "docente_atual": "RENAN",
                "matriculados": 33,
                "capacidade": 40,
            },
        ]
    )


def _preferences() -> pd.DataFrame:
    return pd.DataFrame(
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


def _variable_map():
    allocations = _allocations()

    professor_candidates = (
        build_professor_decision_candidates(
            allocations,
            _preferences(),
        )
    )

    time_candidates = (
        build_time_decision_candidates(
            allocations
        )
    )

    return AllocationDecisionVariableMap(
        professor_candidates,
        time_candidates,
    )


def test_variable_map_has_professor_and_time_atoms():
    variable_map = _variable_map()

    # 2 professores
    # +
    # 2 encontros × 25 horários
    assert len(variable_map) == 52


def test_professor_atom_can_be_retrieved():
    variable_map = _variable_map()

    atom = ProfessorAtom(
        course_code="QXD0176",
        section_code="01A",
        professor="RENAN",
    )

    variable = (
        variable_map.get_variable(
            atom
        )
    )

    assert (
        variable_map.get_atom(variable)
        == atom
    )


def test_time_atom_can_be_retrieved():
    variable_map = _variable_map()

    atom = TimeAtom(
        course_code="QXD0176",
        section_code="01A",
        meeting_index=0,
        meeting=Meeting(
            day="QUI",
            start_time="10:00",
            end_time="12:00",
        ),
    )

    variable = (
        variable_map.get_variable(
            atom
        )
    )

    assert (
        variable_map.get_atom(variable)
        == atom
    )


def test_same_time_for_different_meeting_indices_is_distinct():
    variable_map = _variable_map()

    first = TimeAtom(
        course_code="QXD0176",
        section_code="01A",
        meeting_index=0,
        meeting=Meeting(
            day="SEX",
            start_time="18:00",
            end_time="20:00",
        ),
    )

    second = TimeAtom(
        course_code="QXD0176",
        section_code="01A",
        meeting_index=1,
        meeting=Meeting(
            day="SEX",
            start_time="18:00",
            end_time="20:00",
        ),
    )

    assert (
        variable_map.get_variable(first)
        != variable_map.get_variable(second)
    )

def test_room_atom_is_hashable_and_comparable():
    first = RoomAtom(
        course_code="QXD0176",
        section_code="01A",
        meeting_index=0,
        room="BLOCO 2 - SALA 2",
    )

    second = RoomAtom(
        course_code="QXD0176",
        section_code="01A",
        meeting_index=0,
        room="BLOCO 2 - SALA 2",
    )

    assert first == second
    assert hash(first) == hash(second)


def test_room_atoms_differ_by_meeting_index():
    first = RoomAtom(
        course_code="QXD0176",
        section_code="01A",
        meeting_index=0,
        room="BLOCO 2 - SALA 2",
    )

    second = RoomAtom(
        course_code="QXD0176",
        section_code="01A",
        meeting_index=1,
        room="BLOCO 2 - SALA 2",
    )

    assert first != second


def test_room_atoms_differ_by_room():
    first = RoomAtom(
        course_code="QXD0176",
        section_code="01A",
        meeting_index=0,
        room="BLOCO 2 - SALA 2",
    )

    second = RoomAtom(
        course_code="QXD0176",
        section_code="01A",
        meeting_index=0,
        room="BLOCO 3 - SALA 1",
    )

    assert first != second

def test_decision_variable_map_includes_room_atoms():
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
                "horario_candidato": "QUI 10:00-12:00",
            }
        ]
    )

    room_candidates = pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "meeting_index": 0,
                "sala": "BLOCO 1 - SALA 2",
            }
        ]
    )

    variable_map = AllocationDecisionVariableMap(
        professor_candidates,
        time_candidates,
        room_candidates,
    )

    room_atom = RoomAtom(
        course_code="QXD0176",
        section_code="01A",
        meeting_index=0,
        room="BLOCO 1 - SALA 2",
    )

    variable = variable_map.get_variable(
        room_atom
    )

    assert variable > 0
    assert (
        variable_map.get_atom(variable)
        == room_atom
    )


def test_decision_variable_map_without_rooms_still_works():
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
                "horario_candidato": "QUI 10:00-12:00",
            }
        ]
    )

    variable_map = AllocationDecisionVariableMap(
        professor_candidates,
        time_candidates,
    )

    assert len(variable_map) == 2