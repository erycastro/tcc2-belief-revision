import pandas as pd

from timetable_revision.encoding.allocation_constraints import (
    AllocationDecisionHardConstraintEncoder,
)
from timetable_revision.encoding.allocation_variables import (
    AllocationDecisionVariableMap,
    ProfessorAtom,
    TimeAtom,
)
from timetable_revision.domain.sigaa import (
    Meeting,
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


def _build():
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

    variable_map = (
        AllocationDecisionVariableMap(
            professor_candidates,
            time_candidates,
        )
    )

    encoder = (
        AllocationDecisionHardConstraintEncoder(
            professor_candidates,
            time_candidates,
            variable_map,
        )
    )

    return (
        variable_map,
        encoder.encode(),
    )


def test_professor_at_least_one_clause_exists():
    variable_map, clauses = _build()

    renan = variable_map.get_variable(
        ProfessorAtom(
            course_code="QXD0176",
            section_code="01A",
            professor="RENAN",
        )
    )

    livia = variable_map.get_variable(
        ProfessorAtom(
            course_code="QXD0176",
            section_code="01A",
            professor="LIVIA",
        )
    )

    assert [renan, livia] in clauses


def test_professor_at_most_one_clause_exists():
    variable_map, clauses = _build()

    renan = variable_map.get_variable(
        ProfessorAtom(
            course_code="QXD0176",
            section_code="01A",
            professor="RENAN",
        )
    )

    livia = variable_map.get_variable(
        ProfessorAtom(
            course_code="QXD0176",
            section_code="01A",
            professor="LIVIA",
        )
    )

    assert [-renan, -livia] in clauses


def test_each_meeting_has_25_time_options():
    variable_map, clauses = _build()

    for meeting_index in (0, 1):
        variables = []

        for variable in range(
            1,
            len(variable_map) + 1,
        ):
            atom = variable_map.get_atom(
                variable
            )

            if (
                isinstance(atom, TimeAtom)
                and atom.course_code
                == "QXD0176"
                and atom.section_code
                == "01A"
                and atom.meeting_index
                == meeting_index
            ):
                variables.append(variable)

        assert len(variables) == 25

        assert variables in clauses


def test_two_times_of_same_meeting_cannot_both_be_selected():
    variable_map, clauses = _build()

    morning = variable_map.get_variable(
        TimeAtom(
            course_code="QXD0176",
            section_code="01A",
            meeting_index=0,
            meeting=Meeting(
                day="SEG",
                start_time="08:00",
                end_time="10:00",
            ),
        )
    )

    afternoon = variable_map.get_variable(
        TimeAtom(
            course_code="QXD0176",
            section_code="01A",
            meeting_index=0,
            meeting=Meeting(
                day="SEG",
                start_time="13:30",
                end_time="15:30",
            ),
        )
    )

    assert (
        [-morning, -afternoon]
        in clauses
    )


def test_expected_clause_count():
    _, clauses = _build()

    # Professores:
    # 2 cláusulas.
    #
    # Exactly-one de horário:
    # 2 encontros × 301 = 602.
    #
    # Horários distintos dentro da turma:
    # 25 slots × C(2, 2) = 25.
    #
    # Total:
    # 2 + 602 + 25 = 629.

    assert len(clauses) == 629

def test_two_meetings_cannot_use_same_time():
    variable_map, clauses = _build()

    first_meeting = (
        variable_map.get_variable(
            TimeAtom(
                course_code="QXD0176",
                section_code="01A",
                meeting_index=0,
                meeting=Meeting(
                    day="SEG",
                    start_time="08:00",
                    end_time="10:00",
                ),
            )
        )
    )

    second_meeting = (
        variable_map.get_variable(
            TimeAtom(
                course_code="QXD0176",
                section_code="01A",
                meeting_index=1,
                meeting=Meeting(
                    day="SEG",
                    start_time="08:00",
                    end_time="10:00",
                ),
            )
        )
    )

    assert [
        -first_meeting,
        -second_meeting,
    ] in clauses


def test_two_meetings_may_use_different_times():
    variable_map, clauses = _build()

    first_meeting = (
        variable_map.get_variable(
            TimeAtom(
                course_code="QXD0176",
                section_code="01A",
                meeting_index=0,
                meeting=Meeting(
                    day="SEG",
                    start_time="08:00",
                    end_time="10:00",
                ),
            )
        )
    )

    second_meeting = (
        variable_map.get_variable(
            TimeAtom(
                course_code="QXD0176",
                section_code="01A",
                meeting_index=1,
                meeting=Meeting(
                    day="TER",
                    start_time="08:00",
                    end_time="10:00",
                ),
            )
        )
    )

    assert [
        -first_meeting,
        -second_meeting,
    ] not in clauses

def _two_section_build():
    allocations = pd.DataFrame(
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
                "disciplina": "QXD0010",
                "turma": "01A",
                "horario": (
                    "SEG 08:00-10:00"
                ),
                "docente_atual": "RENAN",
                "matriculados": 40,
                "capacidade": 45,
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
            {
                "docente": "RENAN",
                "disciplina": "QXD0010",
                "prioridade": 1,
            },
            {
                "docente": "ATILIO",
                "disciplina": "QXD0010",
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

    clauses = (
        AllocationDecisionHardConstraintEncoder(
            professor_candidates,
            time_candidates,
            variable_map,
        )
        .encode()
    )

    return variable_map, clauses


def test_same_professor_cannot_teach_two_sections_at_same_time():
    variable_map, clauses = (
        _two_section_build()
    )

    professor_first = (
        variable_map.get_variable(
            ProfessorAtom(
                course_code="QXD0176",
                section_code="01A",
                professor="RENAN",
            )
        )
    )

    professor_second = (
        variable_map.get_variable(
            ProfessorAtom(
                course_code="QXD0010",
                section_code="01A",
                professor="RENAN",
            )
        )
    )

    time_first = (
        variable_map.get_variable(
            TimeAtom(
                course_code="QXD0176",
                section_code="01A",
                meeting_index=0,
                meeting=Meeting(
                    day="SEG",
                    start_time="08:00",
                    end_time="10:00",
                ),
            )
        )
    )

    time_second = (
        variable_map.get_variable(
            TimeAtom(
                course_code="QXD0010",
                section_code="01A",
                meeting_index=0,
                meeting=Meeting(
                    day="SEG",
                    start_time="08:00",
                    end_time="10:00",
                ),
            )
        )
    )

    assert [
        -professor_first,
        -time_first,
        -professor_second,
        -time_second,
    ] in clauses


def test_same_professor_may_teach_sections_at_different_times():
    variable_map, clauses = (
        _two_section_build()
    )

    professor_first = (
        variable_map.get_variable(
            ProfessorAtom(
                course_code="QXD0176",
                section_code="01A",
                professor="RENAN",
            )
        )
    )

    professor_second = (
        variable_map.get_variable(
            ProfessorAtom(
                course_code="QXD0010",
                section_code="01A",
                professor="RENAN",
            )
        )
    )

    time_first = (
        variable_map.get_variable(
            TimeAtom(
                course_code="QXD0176",
                section_code="01A",
                meeting_index=0,
                meeting=Meeting(
                    day="SEG",
                    start_time="08:00",
                    end_time="10:00",
                ),
            )
        )
    )

    time_second = (
        variable_map.get_variable(
            TimeAtom(
                course_code="QXD0010",
                section_code="01A",
                meeting_index=0,
                meeting=Meeting(
                    day="TER",
                    start_time="08:00",
                    end_time="10:00",
                ),
            )
        )
    )

    assert [
        -professor_first,
        -time_first,
        -professor_second,
        -time_second,
    ] not in clauses


def test_different_professors_do_not_create_conflict():
    variable_map, clauses = (
        _two_section_build()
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

    atilio = (
        variable_map.get_variable(
            ProfessorAtom(
                course_code="QXD0010",
                section_code="01A",
                professor="ATILIO",
            )
        )
    )

    time_first = (
        variable_map.get_variable(
            TimeAtom(
                course_code="QXD0176",
                section_code="01A",
                meeting_index=0,
                meeting=Meeting(
                    day="SEG",
                    start_time="08:00",
                    end_time="10:00",
                ),
            )
        )
    )

    time_second = (
        variable_map.get_variable(
            TimeAtom(
                course_code="QXD0010",
                section_code="01A",
                meeting_index=0,
                meeting=Meeting(
                    day="SEG",
                    start_time="08:00",
                    end_time="10:00",
                ),
            )
        )
    )

    assert [
        -livia,
        -time_first,
        -atilio,
        -time_second,
    ] not in clauses