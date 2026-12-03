from timetable_revision.domain.allocation_changes import (
    AllocationChange,
    MeetingAllocationChange,
)
from timetable_revision.presentation.allocation_change_formatter import (
    format_allocation_changes,
)


def test_format_room_and_time_changes():
    changes = (
        AllocationChange(
            course_code="QXD0176",
            section_code="01A",
            old_professor="RENAN",
            new_professor="ATILIO",
            schedules=(
                "QUI 13:30-15:30",
            ),
            meeting_changes=(
                MeetingAllocationChange(
                    meeting_index=0,
                    old_schedule=(
                        "QUI 10:00-12:00"
                    ),
                    new_schedule=(
                        "QUI 13:30-15:30"
                    ),
                    old_room="SALA A",
                    new_room="SALA C",
                ),
            ),
        ),
    )

    result = format_allocation_changes(
        changes
    )

    assert (
        "Docente anterior: RENAN"
        in result
    )

    assert (
        "Novo docente: ATILIO"
        in result
    )

    assert (
        "Horário: QUI 10:00-12:00 "
        "-> QUI 13:30-15:30"
        in result
    )

    assert (
        "Sala: SALA A -> SALA C"
        in result
    )


def test_formats_course_name():
    changes = (
        AllocationChange(
            course_code="QXD0176",
            course_name=(
                "APRENDIZADO DE MÁQUINA"
            ),
            section_code="01A",
            old_professor="RENAN",
            new_professor="ATILIO",
            schedules=(
                "QUI 10:00-12:00",
            ),
        ),
    )

    result = format_allocation_changes(
        changes
    )

    assert (
        "QXD0176 - APRENDIZADO DE MÁQUINA "
        "- Turma 01A"
        in result
    )
