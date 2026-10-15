from pathlib import Path

from timetable_revision.application.allocation_revision_pipeline import (
    run_allocation_kernel_revision,
    run_allocation_partial_meet_revision,
)
from timetable_revision.domain.allocation_perturbations import (
    ProfessorUnavailable,
)
from timetable_revision.domain.sigaa import Meeting
from timetable_revision.io.professor_preferences_loader import (
    load_professor_preferences,
)
from timetable_revision.io.sigaa_dataframe import (
    load_sigaa_dataframe,
)
from timetable_revision.presentation.allocation_change_formatter import (
    format_allocation_changes,
)


SIGAA_FILE = Path(
    "data/sigaa/turmas.csv"
)

PREFERENCES_FILE = Path(
    "data/sigaa/preferencias.csv"
)


sigaa = load_sigaa_dataframe(
    SIGAA_FILE
)

preferences = load_professor_preferences(
    PREFERENCES_FILE
)

perturbations = (
    ProfessorUnavailable(
        professor="RENAN GOMES VIEIRA",
        meeting=Meeting(
            "QUI",
            "10:00",
            "12:00",
        ),
    ),
)


print("\n=== ENTRADA SIGAA ===\n")

print(
    sigaa.to_string(
        index=False
    )
)


for name, revision_function in [
    (
        "KERNEL",
        run_allocation_kernel_revision,
    ),
    (
        "PARTIAL MEET",
        run_allocation_partial_meet_revision,
    ),
]:
    print(
        f"\n\n{'=' * 50}"
    )

    print(
        f"=== {name} ==="
    )

    print(
        f"{'=' * 50}\n"
    )

    result = revision_function(
        sigaa,
        preferences,
        perturbations,
    )

    print(
        "--- ALTERAÇÕES ---\n"
    )

    print(
        format_allocation_changes(
            result.changes
        )
    )

    print(
        "\n--- SIGAA REVISADO ---\n"
    )

    print(
        result.revised_sigaa.to_string(
            index=False
        )
    )