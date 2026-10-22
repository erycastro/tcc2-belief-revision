from types import SimpleNamespace

import pandas as pd

from timetable_revision.encoding.allocation_beliefs import (
    AllocationDecisionBeliefEncoder,
)
from timetable_revision.encoding.allocation_variables import (
    AllocationDecisionVariableMap,
)


def _build_variable_map():
    professor_candidates = pd.DataFrame(
        [
            {
                "disciplina": "TESTE",
                "turma": "01",
                "docente_candidato": "Professor A",
            },
            {
                "disciplina": "TESTE",
                "turma": "01",
                "docente_candidato": "Professor B",
            },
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
            },
            {
                "disciplina": "TESTE",
                "turma": "01",
                "meeting_index": 0,
                "horario_candidato":
                    "SEG 10:00-12:00",
            },
        ]
    )

    room_candidates = pd.DataFrame(
        [
            {
                "disciplina": "TESTE",
                "turma": "01",
                "meeting_index": 0,
                "sala": "S101",
            },
            {
                "disciplina": "TESTE",
                "turma": "01",
                "meeting_index": 0,
                "sala": "S102",
            },
        ]
    )

    return AllocationDecisionVariableMap(
        professor_candidates,
        time_candidates,
        room_candidates,
    )


def test_auxiliary_variables_use_fresh_ids():
    variable_map = (
        _build_variable_map()
    )

    semantic_count = len(
        variable_map
    )

    initial_max = (
        variable_map.max_variable
    )

    first_auxiliary = (
        variable_map
        .new_auxiliary_variable()
    )

    second_auxiliary = (
        variable_map
        .new_auxiliary_variable()
    )

    assert (
        first_auxiliary
        == initial_max + 1
    )

    assert (
        second_auxiliary
        == initial_max + 2
    )

    assert (
        variable_map.max_variable
        == initial_max + 2
    )

    # Variáveis técnicas não contam como decisões
    # reais da grade.
    assert len(
        variable_map
    ) == semantic_count

    assert (
        variable_map.auxiliary_variables
        == (
            first_auxiliary,
            second_auxiliary,
        )
    )


def test_multiple_auxiliary_variables_are_consecutive():
    variable_map = (
        _build_variable_map()
    )

    initial_max = (
        variable_map.max_variable
    )

    auxiliaries = (
        variable_map
        .new_auxiliary_variables(4)
    )

    assert auxiliaries == (
        initial_max + 1,
        initial_max + 2,
        initial_max + 3,
        initial_max + 4,
    )

    assert (
        variable_map.max_variable
        == initial_max + 4
    )


def test_belief_selectors_start_after_auxiliary_variables():
    variable_map = (
        _build_variable_map()
    )

    auxiliaries = (
        variable_map
        .new_auxiliary_variables(3)
    )

    # Para testar apenas o namespace SAT não
    # precisamos codificar o conteúdo das crenças.
    # O construtor usa somente a sequência beliefs
    # para reservar os seletores.
    belief_one = object()
    belief_two = object()

    belief_base = SimpleNamespace(
        beliefs=(
            belief_one,
            belief_two,
        )
    )

    encoder = (
        AllocationDecisionBeliefEncoder(
            belief_base,
            variable_map,
        )
    )

    selectors = (
        encoder.assumptions
    )

    assert selectors == (
        max(auxiliaries) + 1,
        max(auxiliaries) + 2,
    )

    assert set(
        selectors
    ).isdisjoint(
        auxiliaries
    )