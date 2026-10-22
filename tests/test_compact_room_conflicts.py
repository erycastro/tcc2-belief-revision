import pandas as pd

from timetable_revision.encoding.allocation_constraints import (
    AllocationDecisionHardConstraintEncoder,
)
from timetable_revision.encoding.allocation_variables import (
    AllocationDecisionVariableMap,
    RoomAtom,
    TimeAtom,
)
from timetable_revision.domain.sigaa import (
    Meeting,
)
from timetable_revision.sat.pysat_oracle import (
    PySATOracle,
)


def _build_encoder(
    meeting_count: int,
):
    professor_candidates = pd.DataFrame(
        [
            {
                "disciplina": "TESTE",
                "turma": "01",
                "docente_candidato":
                    "Professor A",
            }
        ]
    )

    time_candidates = pd.DataFrame(
        [
            {
                "disciplina": "TESTE",
                "turma": "01",
                "meeting_index": index,
                "horario_candidato":
                    "SEG 08:00-10:00",
            }
            for index in range(
                meeting_count
            )
        ]
    )

    room_candidates = pd.DataFrame(
        [
            {
                "disciplina": "TESTE",
                "turma": "01",
                "meeting_index": index,
                "sala": "S101",
            }
            for index in range(
                meeting_count
            )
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
        AllocationDecisionHardConstraintEncoder(
            professor_candidates,
            time_candidates,
            variable_map,
            room_candidates,
        )
    )

    return (
        encoder,
        variable_map,
    )


def _time_variable(
    variable_map,
    meeting_index,
):
    return variable_map.get_variable(
        TimeAtom(
            course_code="TESTE",
            section_code="01",
            meeting_index=meeting_index,
            meeting=Meeting(
                day="SEG",
                start_time="08:00",
                end_time="10:00",
            ),
        )
    )


def _room_variable(
    variable_map,
    meeting_index,
):
    return variable_map.get_variable(
        RoomAtom(
            course_code="TESTE",
            section_code="01",
            meeting_index=meeting_index,
            room="S101",
        )
    )


def test_small_room_conflict_group_uses_pairwise_encoding():
    encoder, variable_map = (
        _build_encoder(
            meeting_count=5
        )
    )

    initial_max = (
        variable_map.max_variable
    )

    clauses = (
        encoder._encode_room_conflicts()
    )

    # C(5, 2) = 10
    assert len(
        clauses
    ) == 10

    # Para grupos pequenos não há necessidade
    # de variáveis auxiliares.
    assert (
        variable_map.max_variable
        == initial_max
    )


def test_large_room_conflict_group_uses_sequential_encoding():
    encoder, variable_map = (
        _build_encoder(
            meeting_count=6
        )
    )

    initial_max = (
        variable_map.max_variable
    )

    clauses = (
        encoder._encode_room_conflicts()
    )

    # Sequential AtMostOne para n=6:
    #
    # 3n - 4 = 14 cláusulas.
    assert len(
        clauses
    ) == 14

    # n - 1 = 5 variáveis auxiliares.
    assert (
        variable_map.max_variable
        == initial_max + 5
    )


def test_compact_room_conflict_rejects_two_simultaneous_occupancies():
    encoder, variable_map = (
        _build_encoder(
            meeting_count=6
        )
    )

    clauses = (
        encoder._encode_room_conflicts()
    )

    first_room = _room_variable(
        variable_map,
        0,
    )

    first_time = _time_variable(
        variable_map,
        0,
    )

    second_room = _room_variable(
        variable_map,
        1,
    )

    second_time = _time_variable(
        variable_map,
        1,
    )

    oracle = PySATOracle()

    try:
        result = oracle.solve(
            clauses=clauses,
            assumptions=(
                first_room,
                first_time,
                second_room,
                second_time,
            ),
        )

        assert not result.satisfiable

    finally:
        oracle.close()


def test_compact_room_conflict_allows_single_occupancy():
    encoder, variable_map = (
        _build_encoder(
            meeting_count=6
        )
    )

    clauses = (
        encoder._encode_room_conflicts()
    )

    first_room = _room_variable(
        variable_map,
        0,
    )

    first_time = _time_variable(
        variable_map,
        0,
    )

    oracle = PySATOracle()

    try:
        result = oracle.solve(
            clauses=clauses,
            assumptions=(
                first_room,
                first_time,
            ),
        )

        assert result.satisfiable

    finally:
        oracle.close()