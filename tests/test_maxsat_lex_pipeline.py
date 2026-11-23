
"""Testes da integracao do RC2 lexicografico com o pipeline de decisoes."""

from types import SimpleNamespace

import pytest

from timetable_revision.application import allocation_revision_pipeline as pipeline
from timetable_revision.domain.allocation_beliefs import (
    RoomAllocationBelief,
    TimeAllocationBelief,
)
from timetable_revision.domain.sigaa import Meeting
from timetable_revision.revision.maxsat_rc2 import RC2MaxSATRevision


def _encoder_with_time_and_rooms(selectors):
    time = TimeAllocationBelief(
        id="keep-time::A::01::0",
        course_code="A",
        section_code="01",
        meeting_index=0,
        meeting=Meeting(
            day="SEG",
            start_time="08:00",
            end_time="10:00",
        ),
    )
    room_beliefs = tuple(
        RoomAllocationBelief(
            id=f"keep-room::{i}",
            course_code="A",
            section_code="01",
            meeting_index=i,
            room=f"R{i}",
        )
        for i in range(len(selectors) - 1)
    )
    beliefs = (time, *room_beliefs)
    mapping = dict(zip(beliefs, selectors))

    return SimpleNamespace(
        assumptions=tuple(selectors),
        belief_base=SimpleNamespace(beliefs=beliefs),
        selector_for=lambda belief: mapping[belief],
    )


def test_integracao_lexicografica_preserva_horario_em_empate():
    encoder = _encoder_with_time_and_rooms((3, 4))
    clauses = [[-3, 1], [-4, 2], [-1, -2]]

    result = pipeline._RC2LexicographicTimeRevision().revise(
        clauses, encoder,
    )

    assert result.optimal_cost == 1
    assert result.secondary_optimal_cost == 0
    assert result.weighted_cost == 2
    assert result.relaxed_selectors == (4,)


def test_integracao_lexicografica_respeita_prioridade_da_hd():
    encoder = _encoder_with_time_and_rooms((5, 6, 7))
    clauses = [
        [-5, 1], [-6, 2], [-7, 3],
        [-1, -2], [-1, -3],
    ]

    result = pipeline._RC2LexicographicTimeRevision().revise(
        clauses, encoder,
    )

    assert result.optimal_cost == 1
    assert result.secondary_optimal_cost == 1
    assert result.weighted_cost == 3
    assert result.relaxed_selectors == (5,)


def test_rc2_padrao_continua_disponivel():
    encoder = _encoder_with_time_and_rooms((3, 4))
    clauses = [[-3, 1], [-4, 2], [-1, -2]]

    result = RC2MaxSATRevision().revise(clauses, encoder)

    assert result.optimal_cost == 1
    assert result.secondary_optimal_cost is None
    assert result.weighted_cost == 1


def test_lexicografico_sem_crenca_temporal_e_rejeitado():
    encoder = SimpleNamespace(
        assumptions=(3,),
        belief_base=SimpleNamespace(beliefs=(
            RoomAllocationBelief(
                id="keep-room::A::01::0::R1",
                course_code="A",
                section_code="01",
                meeting_index=0,
                room="R1",
            ),
        )),
        selector_for=lambda _: 3,
    )

    with pytest.raises(ValueError, match="crencas de horario"):
        pipeline._RC2LexicographicTimeRevision().revise([], encoder)


def test_funcao_publica_usa_operador_lexicografico(monkeypatch):
    sentinel = object()
    arguments = {}

    def fake_run_allocation_decision_revision(**kwargs):
        arguments.update(kwargs)
        return sentinel

    monkeypatch.setattr(
        pipeline,
        "run_allocation_decision_revision",
        fake_run_allocation_decision_revision,
    )

    sigaa = object()
    preferences = object()
    perturbations = ()

    result = pipeline.run_allocation_decision_maxsat_lex_revision(
        sigaa,
        preferences,
        perturbations,
        max_shift_minutes=None,
    )

    assert result is sentinel
    assert arguments["sigaa"] is sigaa
    assert arguments["preferences"] is preferences
    assert arguments["perturbations"] is perturbations
    assert isinstance(
        arguments["operator"],
        pipeline._RC2LexicographicTimeRevision,
    )
