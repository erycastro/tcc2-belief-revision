import pandas as pd
import pytest

from timetable_revision.domain.sigaa import (
    Meeting,
)
from timetable_revision.encoding.allocation_decoder import (
    AllocationDecisionDecoder,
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

    decoder = (
        AllocationDecisionDecoder(
            variable_map,
            professor_candidates,
        )
    )

    return variable_map, decoder


def test_decoder_combines_professor_and_times():
    variable_map, decoder = _build()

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
                meeting=Meeting(
                    day="TER",
                    start_time="08:00",
                    end_time="10:00",
                ),
            )
        )
    )

    second_time = (
        variable_map.get_variable(
            TimeAtom(
                course_code="QXD0176",
                section_code="01A",
                meeting_index=1,
                meeting=Meeting(
                    day="SEX",
                    start_time="10:00",
                    end_time="12:00",
                ),
            )
        )
    )

    dataframe = decoder.decode(
        (
            professor,
            first_time,
            second_time,
        )
    )

    assert len(dataframe) == 2

    assert dataframe[
        "docente"
    ].tolist() == [
        "RENAN",
        "RENAN",
    ]

    assert dataframe[
        "horario"
    ].tolist() == [
        "TER 08:00-10:00",
        "SEX 10:00-12:00",
    ]


def test_decoder_preserves_section_metadata():
    variable_map, decoder = _build()

    model = (
        variable_map.get_variable(
            ProfessorAtom(
                course_code="QXD0176",
                section_code="01A",
                professor="LIVIA",
            )
        ),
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
        ),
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
        ),
    )

    dataframe = decoder.decode(
        model
    )

    assert (
        dataframe["matriculados"]
        .tolist()
        == [33, 33]
    )

    assert (
        dataframe["capacidade"]
        .tolist()
        == [40, 40]
    )


def test_decoder_ignores_selector_literals():
    variable_map, decoder = _build()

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
                meeting=Meeting(
                    day="QUI",
                    start_time="10:00",
                    end_time="12:00",
                ),
            )
        )
    )

    second_time = (
        variable_map.get_variable(
            TimeAtom(
                course_code="QXD0176",
                section_code="01A",
                meeting_index=1,
                meeting=Meeting(
                    day="SEX",
                    start_time="10:00",
                    end_time="12:00",
                ),
            )
        )
    )

    fake_selector = (
        len(variable_map) + 1
    )

    dataframe = decoder.decode(
        (
            professor,
            first_time,
            second_time,
            fake_selector,
        )
    )

    assert len(dataframe) == 2


def test_decoder_requires_professor():
    variable_map, decoder = _build()

    time_variable = (
        variable_map.get_variable(
            TimeAtom(
                course_code="QXD0176",
                section_code="01A",
                meeting_index=0,
                meeting=Meeting(
                    day="QUI",
                    start_time="10:00",
                    end_time="12:00",
                ),
            )
        )
    )

    with pytest.raises(
        ValueError,
        match="Nenhum professor",
    ):
        decoder.decode(
            (time_variable,)
        )

def test_decision_decoder_includes_room_per_meeting():
    professor_candidates = pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "docente_candidato": "RENAN",
                "matriculados": 30,
                "capacidade": 40,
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

    professor_variable = (
        variable_map.get_variable(
            ProfessorAtom(
                course_code="QXD0176",
                section_code="01A",
                professor="RENAN",
            )
        )
    )

    first_time = variable_map.get_variable(
        TimeAtom(
            course_code="QXD0176",
            section_code="01A",
            meeting_index=0,
            meeting=Meeting(
                day="QUI",
                start_time="10:00",
                end_time="12:00",
            ),
        )
    )

    second_time = variable_map.get_variable(
        TimeAtom(
            course_code="QXD0176",
            section_code="01A",
            meeting_index=1,
            meeting=Meeting(
                day="SEX",
                start_time="10:00",
                end_time="12:00",
            ),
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
            room="SALA B",
        )
    )

    decoder = AllocationDecisionDecoder(
        variable_map,
        professor_candidates,
    )

    result = decoder.decode(
        (
            professor_variable,
            first_time,
            second_time,
            first_room,
            second_room,
        )
    )

    assert len(result) == 2

    assert list(
        result["meeting_index"]
    ) == [0, 1]

    assert list(
        result["sala"]
    ) == [
        "SALA A",
        "SALA B",
    ]

    assert list(
        result["horario"]
    ) == [
        "QUI 10:00-12:00",
        "SEX 10:00-12:00",
    ]

    assert list(
        result["docente"]
    ) == [
        "RENAN",
        "RENAN",
    ]