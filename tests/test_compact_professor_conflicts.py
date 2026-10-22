import pandas as pd

from timetable_revision.domain.sigaa import (
    Meeting,
)
from timetable_revision.encoding.allocation_constraints import (
    AllocationDecisionHardConstraintEncoder,
)
from timetable_revision.encoding.allocation_variables import (
    AllocationDecisionVariableMap,
    ProfessorAtom,
    TimeAtom,
)
from timetable_revision.sat.pysat_oracle import (
    PySATOracle,
)


def _build_encoder(
    section_count: int,
    meetings_per_section: int,
):
    professor_candidates = pd.DataFrame(
        [
            {
                "disciplina":
                    f"DISC{section_index}",
                "turma": "01",
                "docente_candidato":
                    "Professor A",
            }
            for section_index in range(
                section_count
            )
        ]
    )

    time_rows = []

    for section_index in range(
        section_count
    ):
        for meeting_index in range(
            meetings_per_section
        ):
            time_rows.append(
                {
                    "disciplina":
                        f"DISC{section_index}",
                    "turma": "01",
                    "meeting_index":
                        meeting_index,
                    "horario_candidato":
                        "SEG 08:00-10:00",
                }
            )

    time_candidates = pd.DataFrame(
        time_rows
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
    )


def _professor_variable(
    variable_map,
    section_index,
):
    return variable_map.get_variable(
        ProfessorAtom(
            course_code=(
                f"DISC{section_index}"
            ),
            section_code="01",
            professor="Professor A",
        )
    )


def _time_variable(
    variable_map,
    section_index,
    meeting_index,
):
    return variable_map.get_variable(
        TimeAtom(
            course_code=(
                f"DISC{section_index}"
            ),
            section_code="01",
            meeting_index=meeting_index,
            meeting=Meeting(
                day="SEG",
                start_time="08:00",
                end_time="10:00",
            ),
        )
    )


def test_professor_conflict_rejects_two_sections():
    encoder, variable_map = (
        _build_encoder(
            section_count=2,
            meetings_per_section=1,
        )
    )

    clauses = (
        encoder
        ._encode_professor_conflicts()
    )

    oracle = PySATOracle()

    try:
        result = oracle.solve(
            clauses=clauses,
            assumptions=(
                _professor_variable(
                    variable_map,
                    0,
                ),
                _time_variable(
                    variable_map,
                    0,
                    0,
                ),
                _professor_variable(
                    variable_map,
                    1,
                ),
                _time_variable(
                    variable_map,
                    1,
                    0,
                ),
            ),
        )

        assert not result.satisfiable

    finally:
        oracle.close()


def test_professor_conflict_allows_single_section():
    encoder, variable_map = (
        _build_encoder(
            section_count=2,
            meetings_per_section=1,
        )
    )

    clauses = (
        encoder
        ._encode_professor_conflicts()
    )

    oracle = PySATOracle()

    try:
        result = oracle.solve(
            clauses=clauses,
            assumptions=(
                _professor_variable(
                    variable_map,
                    0,
                ),
                _time_variable(
                    variable_map,
                    0,
                    0,
                ),
            ),
        )

        assert result.satisfiable

    finally:
        oracle.close()


def test_same_section_is_not_treated_as_professor_conflict():
    encoder, variable_map = (
        _build_encoder(
            section_count=1,
            meetings_per_section=2,
        )
    )

    clauses = (
        encoder
        ._encode_professor_conflicts()
    )

    assert clauses == []

    oracle = PySATOracle()

    try:
        result = oracle.solve(
            clauses=clauses,
            assumptions=(
                _professor_variable(
                    variable_map,
                    0,
                ),
                _time_variable(
                    variable_map,
                    0,
                    0,
                ),
                _time_variable(
                    variable_map,
                    0,
                    1,
                ),
            ),
        )

        assert result.satisfiable

    finally:
        oracle.close()