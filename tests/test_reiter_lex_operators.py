
"""Testes das variantes Reiter com desempate por horarios."""

from types import SimpleNamespace

import pytest

from timetable_revision.domain.allocation_beliefs import (
    RoomAllocationBelief,
    TimeAllocationBelief,
)
from timetable_revision.domain.sigaa import Meeting
from timetable_revision.revision.kernel_reiter_lex import (
    ReiterKernelLexRevision,
)
from timetable_revision.revision.partial_meet_reiter_lex import (
    ReiterPartialMeetLexRevision,
)
from timetable_revision.sat.pysat_oracle import PySATOracle


def make_encoder(selectors, time_selector):
    mapping = {}

    for number, selector in enumerate(selectors):
        if selector == time_selector:
            belief = TimeAllocationBelief(
                id=f"time-{selector}",
                course_code="A",
                section_code="01",
                meeting_index=0,
                meeting=Meeting(
                    day="SEG",
                    start_time="08:00",
                    end_time="10:00",
                ),
            )
        else:
            belief = RoomAllocationBelief(
                id=f"room-{selector}",
                course_code="A",
                section_code="01",
                meeting_index=number,
                room=f"R{selector}",
            )

        mapping[selector] = belief

    return SimpleNamespace(
        assumptions=tuple(selectors),
        belief_for_selector=mapping.__getitem__,
    )


@pytest.mark.parametrize(
    "operator_class",
    (
        ReiterKernelLexRevision,
        ReiterPartialMeetLexRevision,
    ),
)
def test_desempate_preserva_horario(operator_class):
    encoder = make_encoder(
        (3, 4),
        time_selector=3,
    )

    clauses = [
        [-3, 1],
        [-4, 2],
        [-1, -2],
    ]

    result = operator_class(
        PySATOracle()
    ).revise(
        clauses,
        encoder,
    )

    assert result.removed_beliefs == (
        encoder.belief_for_selector(4),
    )

    assert (
        encoder.belief_for_selector(3)
        in result.retained_beliefs
    )


@pytest.mark.parametrize(
    "operator_class",
    (
        ReiterKernelLexRevision,
        ReiterPartialMeetLexRevision,
    ),
)
def test_nao_aumenta_hd_para_preservar_horario(
    operator_class,
):
    encoder = make_encoder(
        (5, 6, 7),
        time_selector=5,
    )

    clauses = [
        [-5, 1],
        [-6, 2],
        [-7, 3],
        [-1, -2],
        [-1, -3],
    ]

    result = operator_class(
        PySATOracle()
    ).revise(
        clauses,
        encoder,
    )

    # Relaxar horario 5 gera HD=1.
    # Preserva-lo exigiria relaxar salas 6 e 7: HD=2.
    assert result.removed_beliefs == (
        encoder.belief_for_selector(5),
    )


@pytest.mark.parametrize(
    "operator_class",
    (
        ReiterKernelLexRevision,
        ReiterPartialMeetLexRevision,
    ),
)
def test_sem_conflito_preserva_tudo(operator_class):
    encoder = make_encoder(
        (3, 4),
        time_selector=3,
    )

    clauses = [
        [-3, 1],
        [-4, 2],
    ]

    result = operator_class(
        PySATOracle()
    ).revise(
        clauses,
        encoder,
    )

    assert result.removed_beliefs == ()

    assert set(result.retained_beliefs) == {
        encoder.belief_for_selector(3),
        encoder.belief_for_selector(4),
    }
