import csv
from pathlib import Path

from timetable_revision.domain.sigaa import (
    CourseSection,
    Meeting,
    SigaaInput,
)


def _parse_meetings(value: str) -> tuple[Meeting, ...]:
    meetings = []

    for raw_meeting in value.split("|"):
        raw_meeting = raw_meeting.strip()

        day, time_range = raw_meeting.split(" ", 1)
        start_time, end_time = time_range.split("-", 1)

        meetings.append(
            Meeting(
                day=day.strip(),
                start_time=start_time.strip(),
                end_time=end_time.strip(),
            )
        )

    return tuple(meetings)


def load_sigaa_input(path: str | Path) -> SigaaInput:
    sections = []

    with open(
        path,
        encoding="utf-8-sig",
        newline="",
    ) as file:
        reader = csv.DictReader(
            file,
            delimiter=";",
        )

        for row in reader:
            sections.append(
                CourseSection(
                    course_code=row["disciplina"].strip(),
                    section_code=row["turma"].strip(),
                    professor=row["docente"].strip(),
                    meetings=_parse_meetings(
                        row["horarios"]
                    ),
                    enrolled=int(row["matriculados"]),
                    capacity=int(row["capacidade"]),
                )
            )

    return SigaaInput(
        sections=tuple(sections)
    )