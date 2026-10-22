import pandas as pd

from timetable_revision.domain.sigaa import (
    Meeting,
)
from timetable_revision.encoding.allocation_constraints import (
    AllocationDecisionHardConstraintEncoder,
)
from timetable_revision.encoding.allocation_variables import (
    AllocationDecisionVariableMap,
    RoomAtom,
    TimeAtom,
)
from timetable_revision.sat.pysat_oracle import (
    PySATOracle,
)


def _build_time_encoder():
    professor_candidates = pd.DataFrame(
        [
            {
                "disciplina": "TESTE",
                "turma": "01",
                "docente_candidato": "Professor A",
            }
        ]
    )

    time_candidates = pd.DataFrame(
        [
            {
                "disciplina": "TESTE",
                "turma": "01",
                "meeting_index": 0,
                "horario_candidato":
                    f"SEG {hour:02d}:00-{hour + 1:02d}:00",
            }
            for hour in range(
                1,
                7,
            )
        ]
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
        encoder,
        variable_map,
        time_candidates,
    )


def _build_room_encoder():
    professor_candidates = pd.DataFrame(
        [
            {
                "disciplina": "TESTE",
                "turma": "01",
                "docente_candidato": "Professor A",
            }
        ]
    )

    time_candidates = pd.DataFrame(
        [
            {
                "disciplina": "TESTE",
                "turma": "01",
                "meeting_index": 0,
                "horario_candidato":
                    "SEG 08:00-10:00",
            }
        ]
    )

    room_candidates = pd.DataFrame(
        [
            {
                "disciplina": "TESTE",
                "turma": "01",
                "meeting_index": 0,
                "sala": f"S{index:03d}",
            }
            for index in range(
                1,
                7,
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


def test_pairwise_time_exactly_one_clause_count():
    encoder, _, _ = (
        _build_time_encoder()
    )

    clauses = (
        encoder
        ._encode_exactly_one_time_per_meeting()
    )

    # 1 AtLeastOne
    # +
    # C(6, 2) = 15 AtMostOne
    assert len(clauses) == 16


def test_pairwise_room_exactly_one_clause_count():
    encoder, _ = (
        _build_room_encoder()
    )

    clauses = (
        encoder
        ._encode_exactly_one_room_per_meeting()
    )

    # 1 AtLeastOne
    # +
    # C(6, 2) = 15 AtMostOne
    assert len(clauses) == 16


def test_exactly_one_time_rejects_two_selected_times():
    encoder, variable_map, _ = (
        _build_time_encoder()
    )

    clauses = (
        encoder
        ._encode_exactly_one_time_per_meeting()
    )

    first = (
        variable_map.get_variable(
            TimeAtom(
                course_code="TESTE",
                section_code="01",
                meeting_index=0,
                meeting=Meeting(
                    day="SEG",
                    start_time="01:00",
                    end_time="02:00",
                ),
            )
        )
    )

    second = (
        variable_map.get_variable(
            TimeAtom(
                course_code="TESTE",
                section_code="01",
                meeting_index=0,
                meeting=Meeting(
                    day="SEG",
                    start_time="02:00",
                    end_time="03:00",
                ),
            )
        )
    )

    oracle = PySATOracle()

    try:
        result = oracle.solve(
            clauses=clauses,
            assumptions=(
                first,
                second,
            ),
        )

        assert not result.satisfiable

    finally:
        oracle.close()


def test_exactly_one_time_allows_one_selected_time():
    encoder, variable_map, _ = (
        _build_time_encoder()
    )

    clauses = (
        encoder
        ._encode_exactly_one_time_per_meeting()
    )

    selected = (
        variable_map.get_variable(
            TimeAtom(
                course_code="TESTE",
                section_code="01",
                meeting_index=0,
                meeting=Meeting(
                    day="SEG",
                    start_time="01:00",
                    end_time="02:00",
                ),
            )
        )
    )

    oracle = PySATOracle()

    try:
        result = oracle.solve(
            clauses=clauses,
            assumptions=(
                selected,
            ),
        )

        assert result.satisfiable

    finally:
        oracle.close()


def test_exactly_one_time_rejects_no_selected_time():
    encoder, variable_map, candidates = (
        _build_time_encoder()
    )

    clauses = (
        encoder
        ._encode_exactly_one_time_per_meeting()
    )

    variables = []

    for row in candidates.itertuples(
        index=False
    ):
        day, time_range = (
            row.horario_candidato.split(
                " ",
                1,
            )
        )

        start_time, end_time = (
            time_range.split(
                "-",
                1,
            )
        )

        variables.append(
            variable_map.get_variable(
                TimeAtom(
                    course_code="TESTE",
                    section_code="01",
                    meeting_index=0,
                    meeting=Meeting(
                        day=day,
                        start_time=start_time,
                        end_time=end_time,
                    ),
                )
            )
        )

    oracle = PySATOracle()

    try:
        result = oracle.solve(
            clauses=clauses,
            assumptions=tuple(
                -variable
                for variable in variables
            ),
        )

        assert not result.satisfiable

    finally:
        oracle.close()


def test_exactly_one_room_rejects_two_selected_rooms():
    encoder, variable_map = (
        _build_room_encoder()
    )

    clauses = (
        encoder
        ._encode_exactly_one_room_per_meeting()
    )

    first = (
        variable_map.get_variable(
            RoomAtom(
                course_code="TESTE",
                section_code="01",
                meeting_index=0,
                room="S001",
            )
        )
    )

    second = (
        variable_map.get_variable(
            RoomAtom(
                course_code="TESTE",
                section_code="01",
                meeting_index=0,
                room="S002",
            )
        )
    )

    oracle = PySATOracle()

    try:
        result = oracle.solve(
            clauses=clauses,
            assumptions=(
                first,
                second,
            ),
        )

        assert not result.satisfiable

    finally:
        oracle.close()