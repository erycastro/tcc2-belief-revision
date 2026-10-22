import pandas as pd

from timetable_revision.domain.allocation_beliefs import (
    AllocationDecisionBeliefBase,
    ProfessorAllocationBelief,
    TimeAllocationBelief,
    RoomAllocationBelief,
)
from timetable_revision.encoding.allocation_beliefs import (
    AllocationDecisionBeliefEncoder,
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


def _build():
    allocations = _allocations()

    professors = (
        build_professor_decision_candidates(
            allocations,
            _preferences(),
        )
    )

    times = (
        build_time_decision_candidates(
            allocations
        )
    )

    variable_map = (
        AllocationDecisionVariableMap(
            professors,
            times,
        )
    )

    belief_base = (
        AllocationDecisionBeliefBase
        .from_allocations(
            allocations
        )
    )

    encoder = (
        AllocationDecisionBeliefEncoder(
            belief_base,
            variable_map,
        )
    )

    return (
        variable_map,
        belief_base,
        encoder,
    )


def test_two_meeting_section_has_three_beliefs():
    _, belief_base, _ = _build()

    assert len(
        belief_base.beliefs
    ) == 3


def test_section_has_only_one_professor_belief():
    _, belief_base, _ = _build()

    professor_beliefs = [
        belief
        for belief in belief_base.beliefs
        if isinstance(
            belief,
            ProfessorAllocationBelief,
        )
    ]

    assert len(
        professor_beliefs
    ) == 1

    assert (
        professor_beliefs[0].professor
        == "RENAN"
    )


def test_section_has_one_time_belief_per_meeting():
    _, belief_base, _ = _build()

    time_beliefs = [
        belief
        for belief in belief_base.beliefs
        if isinstance(
            belief,
            TimeAllocationBelief,
        )
    ]

    assert len(time_beliefs) == 2

    assert {
        belief.meeting_index
        for belief in time_beliefs
    } == {
        0,
        1,
    }


def test_belief_encoder_points_to_original_atoms():
    variable_map, belief_base, encoder = (
        _build()
    )

    clauses = encoder.encode()

    for belief in belief_base.beliefs:
        selector = encoder.selector_for(
            belief
        )

        if isinstance(
            belief,
            ProfessorAllocationBelief,
        ):
            atom = ProfessorAtom(
                course_code=(
                    belief.course_code
                ),
                section_code=(
                    belief.section_code
                ),
                professor=belief.professor,
            )

        else:
            atom = TimeAtom(
                course_code=(
                    belief.course_code
                ),
                section_code=(
                    belief.section_code
                ),
                meeting_index=(
                    belief.meeting_index
                ),
                meeting=belief.meeting,
            )

        variable = (
            variable_map.get_variable(
                atom
            )
        )

        assert [
            -selector,
            variable,
        ] in clauses


def test_selectors_start_after_domain_variables():
    variable_map, _, encoder = _build()

    assumptions = (
        encoder.assumptions
    )

    assert len(assumptions) == 3

    assert min(
        assumptions
    ) == len(variable_map) + 1

def test_two_meeting_section_with_rooms_has_five_beliefs():
    allocations = pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "horario": "QUI 10:00-12:00",
                "docente_atual": "RENAN",
                "sala": "SALA A",
            },
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "horario": "SEX 10:00-12:00",
                "docente_atual": "RENAN",
                "sala": "SALA B",
            },
        ]
    )

    belief_base = (
        AllocationDecisionBeliefBase
        .from_allocations(
            allocations
        )
    )

    assert len(belief_base.beliefs) == 5

    room_beliefs = [
        belief
        for belief in belief_base.beliefs
        if isinstance(
            belief,
            RoomAllocationBelief,
        )
    ]

    assert len(room_beliefs) == 2

    assert {
        (
            belief.meeting_index,
            belief.room,
        )
        for belief in room_beliefs
    } == {
        (0, "SALA A"),
        (1, "SALA B"),
    }


def test_room_belief_is_encoded_as_room_atom():
    allocations = pd.DataFrame(
        [
            {
                "disciplina": "QXD0176",
                "turma": "01A",
                "horario": "QUI 10:00-12:00",
                "docente_atual": "RENAN",
                "sala": "SALA A",
            }
        ]
    )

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

    belief_base = (
        AllocationDecisionBeliefBase
        .from_allocations(
            allocations
        )
    )

    variable_map = (
        AllocationDecisionVariableMap(
            professor_candidates,
            time_candidates,
            room_candidates,
        )
    )

    encoder = AllocationDecisionBeliefEncoder(
        belief_base,
        variable_map,
    )

    clauses = encoder.encode()

    room_belief = next(
        belief
        for belief in belief_base.beliefs
        if isinstance(
            belief,
            RoomAllocationBelief,
        )
    )

    selector = encoder.selector_for(
        room_belief
    )

    room_variable = (
        variable_map.get_variable(
            RoomAtom(
                course_code="QXD0176",
                section_code="01A",
                meeting_index=0,
                room="SALA A",
            )
        )
    )

    assert [
        -selector,
        room_variable,
    ] in clauses