import pandas as pd

from timetable_revision.io.sigaa_dataframe import (
    add_meeting_indices,
    build_professor_decision_candidates,
    build_time_decision_candidates,
    build_room_decision_candidates,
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


def test_meeting_indices_are_created_per_section():
    indexed = add_meeting_indices(
        _allocations()
    )

    assert indexed[
        "meeting_index"
    ].tolist() == [0, 1]


def test_professor_candidates_are_per_section():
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

    candidates = (
        build_professor_decision_candidates(
            _allocations(),
            preferences,
        )
    )

    # Duas opções de professor para uma turma.
    # Não são duplicadas pelos dois encontros.
    assert len(candidates) == 2

    assert set(
        candidates[
            "docente_candidato"
        ]
    ) == {
        "RENAN",
        "LIVIA",
    }


def test_two_meetings_generate_50_time_candidates():
    candidates = (
        build_time_decision_candidates(
            _allocations()
        )
    )

    assert len(candidates) == 50

    counts = (
        candidates.groupby(
            "meeting_index"
        )
        .size()
        .to_dict()
    )

    assert counts == {
        0: 25,
        1: 25,
    }


def test_original_time_is_in_candidate_domain():
    candidates = (
        build_time_decision_candidates(
            _allocations()
        )
    )

    first_meeting = candidates[
        candidates["meeting_index"] == 0
    ]

    second_meeting = candidates[
        candidates["meeting_index"] == 1
    ]

    assert (
        "QUI 10:00-12:00"
        in set(
            first_meeting[
                "horario_candidato"
            ]
        )
    )

    assert (
        "SEX 10:00-12:00"
        in set(
            second_meeting[
                "horario_candidato"
            ]
        )
    )


def test_friday_evening_is_candidate_for_every_meeting():
    candidates = (
        build_time_decision_candidates(
            _allocations()
        )
    )

    for meeting_index in (0, 1):
        meeting_candidates = candidates[
            candidates["meeting_index"]
            == meeting_index
        ]

        assert (
            "SEX 18:00-20:00"
            in set(
                meeting_candidates[
                    "horario_candidato"
                ]
            )
        )

def test_build_room_decision_candidates():
    allocations = pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "horario": "QUI 10:00-12:00",
            },
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "horario": "SEX 10:00-12:00",
            },
        ]
    )

    rooms = pd.DataFrame(
        [
            {
                "sala": "BLOCO 1 - SALA 2",
                "capacidade": 55,
            },
            {
                "sala": "BLOCO 3 - SALA 1",
                "capacidade": 52,
            },
        ]
    )

    candidates = (
        build_room_decision_candidates(
            allocations,
            rooms,
        )
    )

    assert len(candidates) == 4

    assert set(
        candidates["meeting_index"]
    ) == {0, 1}

    assert set(
        candidates["sala"]
    ) == {
        "BLOCO 1 - SALA 2",
        "BLOCO 3 - SALA 1",
    }


def test_room_candidates_preserve_capacity():
    allocations = pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "horario": "QUI 10:00-12:00",
            }
        ]
    )

    rooms = pd.DataFrame(
        [
            {
                "sala": "BLOCO 1 - SALA 2",
                "capacidade": 55,
            }
        ]
    )

    candidates = (
        build_room_decision_candidates(
            allocations,
            rooms,
        )
    )

    assert (
        candidates.iloc[0][
            "sala_capacidade"
        ]
        == 55
    )


def test_room_candidates_do_not_duplicate_rooms():
    allocations = pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "horario": "QUI 10:00-12:00",
            }
        ]
    )

    rooms = pd.DataFrame(
        [
            {
                "sala": "BLOCO 1 - SALA 2",
                "capacidade": 55,
            },
            {
                "sala": "BLOCO 1 - SALA 2",
                "capacidade": 55,
            },
        ]
    )

    candidates = (
        build_room_decision_candidates(
            allocations,
            rooms,
        )
    )

    assert len(candidates) == 1