
"""Testes da integracao dos operadores Reiter lexicograficos."""

import pytest

from timetable_revision.application import (
    allocation_reiter_lex_pipeline as lex_pipeline,
)
from timetable_revision.revision.kernel_reiter_lex import (
    ReiterKernelLexRevision,
)
from timetable_revision.revision.partial_meet_reiter_lex import (
    ReiterPartialMeetLexRevision,
)


VARIANTS = (
    (
        "run_allocation_decision_reiter_kernel_lex_revision",
        ReiterKernelLexRevision,
    ),
    (
        "run_allocation_decision_reiter_partial_meet_lex_revision",
        ReiterPartialMeetLexRevision,
    ),
)


@pytest.mark.parametrize(
    "function_name, expected_operator",
    VARIANTS,
)
def test_funcao_publica_utiliza_operador_correto(
    monkeypatch,
    function_name,
    expected_operator,
):
    """Confirma que cada funcao seleciona o operador certo."""

    captured = {}
    sentinel = object()

    def fake_pipeline(**kwargs):
        captured.update(kwargs)
        return sentinel

    monkeypatch.setattr(
        lex_pipeline,
        "run_allocation_decision_revision",
        fake_pipeline,
    )

    sigaa = object()
    preferences = object()
    perturbations = ()

    revision_function = getattr(
        lex_pipeline,
        function_name,
    )

    result = revision_function(
        sigaa=sigaa,
        preferences=preferences,
        perturbations=perturbations,
    )

    assert result is sentinel

    assert captured["sigaa"] is sigaa
    assert captured["preferences"] is preferences
    assert captured["perturbations"] is perturbations

    assert isinstance(
        captured["operator"],
        expected_operator,
    )

    assert captured["rooms"] is None
    assert captured["original_allocations"] is None
    assert captured["max_shift_minutes"] is None


@pytest.mark.parametrize(
    "function_name, expected_operator",
    VARIANTS,
)
def test_preserva_parametros_do_pipeline(
    monkeypatch,
    function_name,
    expected_operator,
):
    """Confirma propagacao das entradas e janela temporal."""

    captured = {}
    sentinel = object()

    def fake_pipeline(**kwargs):
        captured.update(kwargs)
        return sentinel

    monkeypatch.setattr(
        lex_pipeline,
        "run_allocation_decision_revision",
        fake_pipeline,
    )

    sigaa = object()
    preferences = object()
    rooms = object()
    allocations = object()
    perturbations = (object(),)

    revision_function = getattr(
        lex_pipeline,
        function_name,
    )

    result = revision_function(
        sigaa=sigaa,
        preferences=preferences,
        perturbations=perturbations,
        rooms=rooms,
        original_allocations=allocations,
        max_shift_minutes=120,
    )

    assert result is sentinel

    assert captured["sigaa"] is sigaa
    assert captured["preferences"] is preferences
    assert captured["perturbations"] is perturbations
    assert captured["rooms"] is rooms

    assert (
        captured["original_allocations"]
        is allocations
    )

    assert captured["max_shift_minutes"] == 120

    assert isinstance(
        captured["operator"],
        expected_operator,
    )
