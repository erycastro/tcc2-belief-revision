from pathlib import Path

from timetable_revision.application.allocation_revision_pipeline import (
    run_allocation_kernel_revision,
    run_allocation_reiter_kernel_revision,
)
from timetable_revision.io.allocation_perturbation_loader import (
    load_allocation_perturbations,
)
from timetable_revision.io.professor_preferences_loader import (
    load_professor_preferences,
)
from timetable_revision.io.sigaa_dataframe import (
    load_sigaa_dataframe,
)


def load_small_instance():
    data_dir = Path(
        "data/sigaa"
    )

    sigaa = load_sigaa_dataframe(
        data_dir / "turmas.csv"
    )

    preferences = (
        load_professor_preferences(
            data_dir / "preferencias.csv"
        )
    )

    perturbations = (
        load_allocation_perturbations(
            data_dir
            / "perturbacoes_alocacao.csv"
        )
    )

    return (
        sigaa,
        preferences,
        perturbations,
    )


def test_reiter_matches_exact_kernel():
    (
        sigaa,
        preferences,
        perturbations,
    ) = load_small_instance()

    exact_result = (
        run_allocation_kernel_revision(
            sigaa=sigaa,
            preferences=preferences,
            perturbations=perturbations,
        )
    )

    reiter_result = (
        run_allocation_reiter_kernel_revision(
            sigaa=sigaa,
            preferences=preferences,
            perturbations=perturbations,
        )
    )

    assert (
        reiter_result.changes
        == exact_result.changes
    )

    assert (
        reiter_result.revised_sigaa
        .to_dict("records")
        ==
        exact_result.revised_sigaa
        .to_dict("records")
    )


def test_reiter_preserves_everything_without_perturbation():
    (
        sigaa,
        preferences,
        _,
    ) = load_small_instance()

    result = (
        run_allocation_reiter_kernel_revision(
            sigaa=sigaa,
            preferences=preferences,
            perturbations=(),
        )
    )

    assert result.changes == ()

    assert (
        result.revised_sigaa
        .to_dict("records")
        ==
        sigaa.to_dict("records")
    )