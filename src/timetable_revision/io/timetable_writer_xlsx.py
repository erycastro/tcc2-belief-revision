from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from timetable_revision.domain.instance import TimetableInstance
from timetable_revision.domain.solution import TimetableSolution


def write_timetable_xlsx(
    solution: TimetableSolution,
    instance: TimetableInstance,
    path: str | Path,
) -> None:
    path = Path(path)

    courses = {
        course.id: course
        for course in instance.courses
    }

    professors = {
        professor.id: professor
        for professor in instance.professors
    }

    allocation_by_slot_room = {}

    for assignment in solution.assignments:
        course = courses[assignment.course_id]
        professor = professors[course.professor_id]

        allocation_by_slot_room[
            (assignment.timeslot_id, assignment.room_id)
        ] = f"{course.name}\n{professor.name}"

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Grade Revisada"

    total_columns = 2 + len(instance.rooms)

    # Título
    sheet.merge_cells(
        start_row=1,
        start_column=1,
        end_row=1,
        end_column=total_columns,
    )
    title_cell = sheet.cell(row=1, column=1)
    title_cell.value = "Grade Revisada"
    title_cell.font = Font(bold=True, size=14)
    title_cell.alignment = Alignment(
        horizontal="center",
        vertical="center",
    )

    # Cabeçalho
    header_row = 3
    headers = ["Dia", "Horário", *[room.id for room in instance.rooms]]

    for column_index, header in enumerate(headers, start=1):
        cell = sheet.cell(row=header_row, column=column_index)
        cell.value = header
        cell.font = Font(bold=True)
        cell.fill = PatternFill(
            fill_type="solid",
            fgColor="D9D9D9",
        )
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
        )

    # Conteúdo
    content_start_row = 4

    for offset, timeslot in enumerate(instance.timeslots):
        row_index = content_start_row + offset

        sheet.cell(row=row_index, column=1).value = timeslot.day
        sheet.cell(row=row_index, column=2).value = timeslot.period

        for room_offset, room in enumerate(instance.rooms, start=3):
            content = allocation_by_slot_room.get(
                (timeslot.id, room.id),
                "",
            )

            sheet.cell(row=row_index, column=room_offset).value = content

    # Estilo geral
    thin_border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )

    for row in sheet.iter_rows(
        min_row=header_row,
        max_row=content_start_row + len(instance.timeslots) - 1,
        min_col=1,
        max_col=total_columns,
    ):
        for cell in row:
            cell.border = thin_border
            cell.alignment = Alignment(
                horizontal="center",
                vertical="center",
                wrap_text=True,
            )

    # Largura das colunas
    sheet.column_dimensions["A"].width = 18
    sheet.column_dimensions["B"].width = 12

    for column_index in range(3, total_columns + 1):
        column_letter = sheet.cell(row=header_row, column=column_index).column_letter
        sheet.column_dimensions[column_letter].width = 28

    # Altura das linhas
    sheet.row_dimensions[1].height = 24
    sheet.row_dimensions[header_row].height = 22

    for row_index in range(
        content_start_row,
        content_start_row + len(instance.timeslots),
    ):
        sheet.row_dimensions[row_index].height = 36

    workbook.save(path)