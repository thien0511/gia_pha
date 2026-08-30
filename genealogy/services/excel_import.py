import io
import re
import unicodedata
import uuid
import zipfile
from dataclasses import dataclass, field

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

from genealogy.constants import MAX_PEOPLE
from genealogy.models import ClanSettings, Marriage, ParentChild, Person


IMPORT_SCHEMA_VERSION = "1"

GUIDE_SHEET = "Hướng dẫn"
PEOPLE_SHEET = "Thành viên"
PARENT_SHEET = "Cha mẹ - Con"
MARRIAGE_SHEET = "Vợ chồng"
LOOKUP_SHEET = "Danh mục"

PEOPLE_HEADERS = [
    "Mã người",
    "Họ và tên",
    "Tên thường gọi",
    "Giới tính",
    "Thuộc dòng họ",
    "Ngày sinh",
    "Tháng sinh",
    "Năm sinh",
    "Ngày mất",
    "Tháng mất",
    "Năm mất",
    "Ngày giỗ",
    "Tháng giỗ",
    "Loại lịch giỗ",
    "Tháng nhuận",
    "Quê quán",
    "Nơi ở",
    "Tiểu sử",
    "Là thủy tổ",
]
PARENT_HEADERS = ["Mã cha/mẹ", "Mã người con", "Loại quan hệ"]
MARRIAGE_HEADERS = [
    "Mã người 1",
    "Mã người 2",
    "Năm bắt đầu",
    "Năm kết thúc",
    "Thứ bậc người vợ",
]
LOOKUP_HEADERS = ["Mã tham chiếu", "Họ và tên", "Năm sinh", "Mã hệ thống"]

FIELD_HEADERS = {
    "full_name": "Họ và tên",
    "familiar_name": "Tên thường gọi",
    "gender": "Giới tính",
    "birth_day": "Ngày sinh",
    "birth_month": "Tháng sinh",
    "birth_year": "Năm sinh",
    "death_day": "Ngày mất",
    "death_month": "Tháng mất",
    "death_year": "Năm mất",
    "memorial_day": "Ngày giỗ",
    "memorial_month": "Tháng giỗ",
    "memorial_calendar": "Loại lịch giỗ",
    "memorial_is_leap_month": "Tháng nhuận",
    "hometown": "Quê quán",
    "residence": "Nơi ở",
    "biography": "Tiểu sử",
    "is_clan_member": "Thuộc dòng họ",
}


class ExcelImportError(ValueError):
    pass


@dataclass
class PersonInput:
    row: int
    code: str
    values: dict
    is_root: bool = False


@dataclass
class ParentInput:
    row: int
    parent_ref: str
    child_ref: str
    relationship_type: str


@dataclass
class MarriageInput:
    row: int
    first_ref: str
    second_ref: str
    start_year: int | None
    end_year: int | None
    wife_order: int


@dataclass
class ImportPlan:
    people: list[PersonInput] = field(default_factory=list)
    parents: list[ParentInput] = field(default_factory=list)
    marriages: list[MarriageInput] = field(default_factory=list)
    existing_refs: dict[str, str] = field(default_factory=dict)
    issues: list[dict] = field(default_factory=list)
    root_code: str | None = None

    @property
    def has_errors(self):
        return any(issue["level"] == "Lỗi" for issue in self.issues)

    @property
    def preview(self):
        return {
            "counts": {
                "people": len(self.people),
                "parents": len(self.parents),
                "marriages": len(self.marriages),
            },
            "issues": self.issues,
            "error_count": sum(issue["level"] == "Lỗi" for issue in self.issues),
            "warning_count": sum(issue["level"] == "Cảnh báo" for issue in self.issues),
            "has_errors": self.has_errors,
        }


def _normalized(value):
    value = unicodedata.normalize("NFD", str(value or "").strip())
    value = "".join(char for char in value if unicodedata.category(char) != "Mn")
    return value.replace("đ", "d").replace("Đ", "D").casefold()


def _code(value):
    return str(value or "").strip().upper()


def _add_issue(plan, level, sheet, row, column, message):
    plan.issues.append(
        {
            "level": level,
            "sheet": sheet,
            "row": row,
            "column": column,
            "message": message,
        }
    )


def _style_table(sheet, headers, widths):
    dark_fill = PatternFill("solid", fgColor="7A2929")
    required_fill = PatternFill("solid", fgColor="F2D7C9")
    thin = Side(style="thin", color="D8C8BB")
    for index, header in enumerate(headers, start=1):
        cell = sheet.cell(1, index, header)
        cell.fill = dark_fill
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = Border(bottom=thin)
        sheet.column_dimensions[cell.column_letter].width = widths[index - 1]
    for row in range(2, MAX_PEOPLE + 2):
        for column in range(1, len(headers) + 1):
            cell = sheet.cell(row, column)
            cell.border = Border(bottom=thin)
            cell.alignment = Alignment(vertical="top", wrap_text=column in (2, 3, 16, 17, 18))
        if sheet.title == PEOPLE_SHEET:
            for column in (1, 2, 4, 5):
                sheet.cell(row, column).fill = required_fill
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = f"A1:{sheet.cell(1, len(headers)).column_letter}{MAX_PEOPLE + 1}"
    sheet.row_dimensions[1].height = 38


def _add_list_validation(sheet, column, values):
    validation = DataValidation(
        type="list",
        formula1='"' + ",".join(values) + '"',
        allow_blank=True,
        error="Hãy chọn một giá trị trong danh sách.",
        errorTitle="Giá trị chưa hợp lệ",
    )
    validation.errorStyle = "stop"
    validation.showErrorMessage = True
    sheet.add_data_validation(validation)
    validation.add(f"{column}2:{column}{MAX_PEOPLE + 1}")


def _add_number_validation(sheet, column, minimum, maximum):
    validation = DataValidation(
        type="whole",
        operator="between",
        formula1=str(minimum),
        formula2=str(maximum),
        allow_blank=True,
        error=f"Chỉ nhập số từ {minimum} đến {maximum}.",
        errorTitle="Số chưa hợp lệ",
    )
    validation.showErrorMessage = True
    sheet.add_data_validation(validation)
    validation.add(f"{column}2:{column}{MAX_PEOPLE + 1}")


def create_import_template_bytes(include_existing=True):
    workbook = Workbook()
    guide = workbook.active
    guide.title = GUIDE_SHEET
    guide.sheet_view.showGridLines = False
    guide.column_dimensions["A"].width = 24
    guide.column_dimensions["B"].width = 86
    guide["A1"] = "MẪU NHẬP DỮ LIỆU GIA PHẢ"
    guide["A1"].font = Font(name="Georgia", size=18, bold=True, color="7A2929")
    guide.merge_cells("A1:B1")
    guide["A2"] = "Phiên bản mẫu"
    guide["B2"] = IMPORT_SCHEMA_VERSION
    instructions = [
        ("Cách nhập", "Nhập mỗi người mới trên một dòng trong sheet Thành viên. Dùng mã ngắn, duy nhất như P001, P002."),
        ("Quan hệ", "Sau khi nhập người, dùng mã người tại hai sheet Cha mẹ - Con và Vợ chồng để tạo liên kết."),
        ("Người đã có", "Nếu đây là mẫu bổ sung, sheet Danh mục có mã HT... để liên kết với người đang có trong hệ thống."),
        ("Ô bắt buộc", "Các ô nền màu nhạt là bắt buộc. Không đổi tên sheet hoặc tiêu đề cột, không gộp ô và không dùng công thức."),
        ("Ngày chưa rõ", "Có thể chỉ nhập năm. Nếu nhập ngày thì phải nhập tháng. Ngày và tháng giỗ phải được nhập cùng nhau."),
        ("Ảnh và tài khoản", "Mẫu này không nhập ảnh đại diện, tài khoản hoặc mã PIN."),
        ("An toàn", "Hệ thống sẽ kiểm tra và hiển thị bản xem trước trước khi ghi dữ liệu. Người trùng tên không được tự động gộp."),
    ]
    for row_index, (title, detail) in enumerate(instructions, start=4):
        guide.cell(row_index, 1, title).font = Font(bold=True, color="7A2929")
        guide.cell(row_index, 2, detail).alignment = Alignment(wrap_text=True, vertical="top")
        guide.row_dimensions[row_index].height = 48

    people = workbook.create_sheet(PEOPLE_SHEET)
    _style_table(
        people,
        PEOPLE_HEADERS,
        [14, 26, 20, 14, 17, 12, 12, 12, 12, 12, 12, 12, 12, 17, 14, 24, 24, 38, 14],
    )
    _add_list_validation(people, "D", ["Nam", "Nữ", "Khác", "Chưa rõ"])
    _add_list_validation(people, "E", ["Có", "Không"])
    _add_list_validation(people, "N", ["Âm lịch", "Dương lịch"])
    _add_list_validation(people, "O", ["Có", "Không"])
    _add_list_validation(people, "S", ["Có", "Không"])
    for column in ("F", "I"):
        _add_number_validation(people, column, 1, 31)
    for column in ("G", "J", "M"):
        _add_number_validation(people, column, 1, 12)
    _add_number_validation(people, "L", 1, 30)
    for column in ("H", "K"):
        _add_number_validation(people, column, 1, 9999)

    parents = workbook.create_sheet(PARENT_SHEET)
    _style_table(parents, PARENT_HEADERS, [20, 20, 20])
    _add_list_validation(parents, "C", ["Con ruột", "Con nuôi"])

    marriages = workbook.create_sheet(MARRIAGE_SHEET)
    _style_table(marriages, MARRIAGE_HEADERS, [20, 20, 16, 16, 22])
    for column in ("C", "D"):
        _add_number_validation(marriages, column, 1, 9999)
    _add_number_validation(marriages, "E", 1, 200)

    lookup = workbook.create_sheet(LOOKUP_SHEET)
    _style_table(lookup, LOOKUP_HEADERS, [18, 30, 14, 42])
    lookup["F1"] = "Giá trị được phép"
    lookup["F1"].font = Font(bold=True, color="7A2929")
    allowed = [
        "Nam / Nữ / Khác / Chưa rõ",
        "Có / Không",
        "Con ruột / Con nuôi",
        "Âm lịch / Dương lịch",
    ]
    for index, value in enumerate(allowed, start=2):
        lookup.cell(index, 6, value)
    if include_existing:
        existing = Person.objects.filter(deleted_at__isnull=True).order_by(
            "full_name", "birth_year", "id"
        )
        for index, person in enumerate(existing, start=1):
            row = index + 1
            lookup.cell(row, 1, f"HT{index:03d}")
            lookup.cell(row, 2, person.full_name)
            lookup.cell(row, 3, person.birth_year)
            lookup.cell(row, 4, str(person.pk))
    lookup.sheet_state = "visible" if include_existing else "hidden"

    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()


def _records(workbook, sheet_name, headers, plan):
    if sheet_name not in workbook.sheetnames:
        _add_issue(plan, "Lỗi", sheet_name, 1, "", f"Thiếu sheet {sheet_name}.")
        return []
    sheet = workbook[sheet_name]
    actual = [str(cell.value or "").strip() for cell in sheet[1]]
    missing = [header for header in headers if header not in actual]
    if missing:
        _add_issue(
            plan,
            "Lỗi",
            sheet_name,
            1,
            "",
            "Thiếu cột: " + ", ".join(missing) + ".",
        )
        return []
    positions = {header: actual.index(header) + 1 for header in headers}
    records = []
    for row_number in range(2, sheet.max_row + 1):
        cells = {header: sheet.cell(row_number, column) for header, column in positions.items()}
        if not any(cell.value not in (None, "") for cell in cells.values()):
            continue
        for header, cell in cells.items():
            if cell.data_type == "f":
                _add_issue(
                    plan,
                    "Lỗi",
                    sheet_name,
                    row_number,
                    header,
                    "Không được dùng công thức trong vùng dữ liệu.",
                )
        records.append((row_number, {header: cell.value for header, cell in cells.items()}))
    return records


def _parse_integer(plan, sheet, row, column, value, minimum=1, maximum=9999):
    if value in (None, ""):
        return None
    try:
        parsed = int(value)
        if isinstance(value, float) and value != parsed:
            raise ValueError
    except (TypeError, ValueError):
        _add_issue(plan, "Lỗi", sheet, row, column, "Cần nhập một số nguyên.")
        return None
    if not minimum <= parsed <= maximum:
        _add_issue(
            plan,
            "Lỗi",
            sheet,
            row,
            column,
            f"Giá trị phải từ {minimum} đến {maximum}.",
        )
        return None
    return parsed


def _parse_choice(plan, sheet, row, column, value, choices, default=None, required=False):
    if value in (None, ""):
        if required:
            _add_issue(plan, "Lỗi", sheet, row, column, "Không được để trống.")
        return default
    result = choices.get(_normalized(value))
    if result is None:
        _add_issue(plan, "Lỗi", sheet, row, column, "Giá trị không nằm trong danh sách cho phép.")
        return default
    return result


def _load_existing_refs(workbook, plan):
    for row, values in _records(workbook, LOOKUP_SHEET, LOOKUP_HEADERS, plan):
        reference = _code(values["Mã tham chiếu"])
        raw_id = str(values["Mã hệ thống"] or "").strip()
        if not reference and not raw_id:
            continue
        if not reference or not raw_id:
            _add_issue(plan, "Lỗi", LOOKUP_SHEET, row, "Mã tham chiếu", "Dòng tham chiếu chưa đầy đủ.")
            continue
        if reference in plan.existing_refs:
            _add_issue(plan, "Lỗi", LOOKUP_SHEET, row, "Mã tham chiếu", "Mã tham chiếu bị trùng.")
            continue
        try:
            person_id = str(uuid.UUID(raw_id))
        except ValueError:
            continue
        if Person.objects.filter(pk=person_id, deleted_at__isnull=True).exists():
            plan.existing_refs[reference] = person_id


def _parse_people(workbook, plan):
    gender_choices = {
        "nam": Person.Gender.MALE,
        "nu": Person.Gender.FEMALE,
        "khac": Person.Gender.OTHER,
        "chua ro": Person.Gender.UNKNOWN,
    }
    boolean_choices = {"co": True, "khong": False}
    calendar_choices = {
        "am lich": Person.CalendarType.LUNAR,
        "duong lich": Person.CalendarType.SOLAR,
    }
    seen_codes = set()
    for row, values in _records(workbook, PEOPLE_SHEET, PEOPLE_HEADERS, plan):
        code = _code(values["Mã người"])
        if not code:
            _add_issue(plan, "Lỗi", PEOPLE_SHEET, row, "Mã người", "Không được để trống.")
        elif not re.fullmatch(r"[A-Z0-9_-]{1,20}", code):
            _add_issue(
                plan,
                "Lỗi",
                PEOPLE_SHEET,
                row,
                "Mã người",
                "Chỉ dùng chữ không dấu, số, dấu gạch ngang hoặc gạch dưới; tối đa 20 ký tự.",
            )
        elif code in seen_codes or code in plan.existing_refs:
            _add_issue(plan, "Lỗi", PEOPLE_SHEET, row, "Mã người", "Mã người bị trùng.")
        seen_codes.add(code)

        full_name = str(values["Họ và tên"] or "").strip()
        if not full_name:
            _add_issue(plan, "Lỗi", PEOPLE_SHEET, row, "Họ và tên", "Không được để trống.")
        person_values = {
            "full_name": full_name,
            "familiar_name": str(values["Tên thường gọi"] or "").strip(),
            "gender": _parse_choice(
                plan, PEOPLE_SHEET, row, "Giới tính", values["Giới tính"],
                gender_choices, Person.Gender.UNKNOWN, required=True,
            ),
            "is_clan_member": _parse_choice(
                plan, PEOPLE_SHEET, row, "Thuộc dòng họ", values["Thuộc dòng họ"],
                boolean_choices, True, required=True,
            ),
            "birth_day": _parse_integer(plan, PEOPLE_SHEET, row, "Ngày sinh", values["Ngày sinh"], 1, 31),
            "birth_month": _parse_integer(plan, PEOPLE_SHEET, row, "Tháng sinh", values["Tháng sinh"], 1, 12),
            "birth_year": _parse_integer(plan, PEOPLE_SHEET, row, "Năm sinh", values["Năm sinh"]),
            "death_day": _parse_integer(plan, PEOPLE_SHEET, row, "Ngày mất", values["Ngày mất"], 1, 31),
            "death_month": _parse_integer(plan, PEOPLE_SHEET, row, "Tháng mất", values["Tháng mất"], 1, 12),
            "death_year": _parse_integer(plan, PEOPLE_SHEET, row, "Năm mất", values["Năm mất"]),
            "memorial_day": _parse_integer(plan, PEOPLE_SHEET, row, "Ngày giỗ", values["Ngày giỗ"], 1, 30),
            "memorial_month": _parse_integer(plan, PEOPLE_SHEET, row, "Tháng giỗ", values["Tháng giỗ"], 1, 12),
            "memorial_calendar": _parse_choice(
                plan, PEOPLE_SHEET, row, "Loại lịch giỗ", values["Loại lịch giỗ"],
                calendar_choices, Person.CalendarType.LUNAR,
            ),
            "memorial_is_leap_month": _parse_choice(
                plan, PEOPLE_SHEET, row, "Tháng nhuận", values["Tháng nhuận"],
                boolean_choices, False,
            ),
            "hometown": str(values["Quê quán"] or "").strip(),
            "residence": str(values["Nơi ở"] or "").strip(),
            "biography": str(values["Tiểu sử"] or "").strip(),
        }
        is_root = _parse_choice(
            plan, PEOPLE_SHEET, row, "Là thủy tổ", values["Là thủy tổ"],
            boolean_choices, False,
        )
        person = Person(**person_values)
        try:
            person.full_clean()
        except ValidationError as exc:
            for field_name, messages in exc.message_dict.items():
                for message in messages:
                    _add_issue(
                        plan,
                        "Lỗi",
                        PEOPLE_SHEET,
                        row,
                        FIELD_HEADERS.get(field_name, field_name),
                        message,
                    )
        if person.birth_year and person.death_year and person.death_year < person.birth_year:
            _add_issue(
                plan, "Cảnh báo", PEOPLE_SHEET, row, "Năm mất",
                "Năm mất đang nhỏ hơn năm sinh; hãy kiểm tra lại.",
            )
        if is_root and not person.can_be_root_person:
            _add_issue(
                plan, "Lỗi", PEOPLE_SHEET, row, "Là thủy tổ",
                "Người được chọn làm thủy tổ phải thuộc dòng họ và không phải nữ.",
            )
        plan.people.append(PersonInput(row=row, code=code, values=person_values, is_root=is_root))

    root_rows = [person for person in plan.people if person.is_root]
    if len(root_rows) > 1:
        for person in root_rows:
            _add_issue(
                plan, "Lỗi", PEOPLE_SHEET, person.row, "Là thủy tổ",
                "Chỉ được chọn một thủy tổ trong file.",
            )
    elif root_rows:
        plan.root_code = root_rows[0].code
        if ClanSettings.load().root_person_id:
            _add_issue(
                plan, "Cảnh báo", PEOPLE_SHEET, root_rows[0].row, "Là thủy tổ",
                "Hệ thống đã có thủy tổ; lựa chọn trong file sẽ không thay đổi thiết lập hiện tại.",
            )


def _resolve_people_for_validation(plan):
    resolved = {person.code: Person(**person.values) for person in plan.people if person.code}
    existing_ids = set(plan.existing_refs.values())
    existing = Person.objects.filter(pk__in=existing_ids, deleted_at__isnull=True)
    existing_by_id = {str(person.pk): person for person in existing}
    for reference, person_id in plan.existing_refs.items():
        if person_id in existing_by_id:
            resolved[reference] = existing_by_id[person_id]
    return resolved


def _parse_parents(workbook, plan, resolved):
    relationship_choices = {
        "con ruot": ParentChild.RelationshipType.BIOLOGICAL,
        "con nuoi": ParentChild.RelationshipType.ADOPTIVE,
    }
    seen = set()
    existing_links = set(
        ParentChild.objects.values_list("parent_id", "child_id")
    )
    code_to_id = {
        reference: uuid.UUID(person_id) for reference, person_id in plan.existing_refs.items()
    }
    parent_slots = {}
    for existing_link in ParentChild.objects.select_related("parent"):
        slot = (str(existing_link.child_id), existing_link.parent.gender)
        parent_slots.setdefault(slot, []).append(existing_link.relationship_type)

    for row, values in _records(workbook, PARENT_SHEET, PARENT_HEADERS, plan):
        parent_ref = _code(values["Mã cha/mẹ"])
        child_ref = _code(values["Mã người con"])
        relationship_type = _parse_choice(
            plan, PARENT_SHEET, row, "Loại quan hệ", values["Loại quan hệ"],
            relationship_choices, ParentChild.RelationshipType.BIOLOGICAL,
        )
        for column, reference in (("Mã cha/mẹ", parent_ref), ("Mã người con", child_ref)):
            if not reference:
                _add_issue(plan, "Lỗi", PARENT_SHEET, row, column, "Không được để trống.")
            elif reference not in resolved:
                _add_issue(plan, "Lỗi", PARENT_SHEET, row, column, "Mã người không tồn tại trong file hoặc Danh mục.")
        pair = (parent_ref, child_ref)
        if parent_ref and parent_ref == child_ref:
            _add_issue(plan, "Lỗi", PARENT_SHEET, row, "Mã người con", "Một người không thể là cha/mẹ của chính mình.")
        if pair in seen:
            _add_issue(plan, "Lỗi", PARENT_SHEET, row, "", "Quan hệ cha/mẹ-con bị trùng trong file.")
        seen.add(pair)
        if parent_ref in code_to_id and child_ref in code_to_id:
            if (code_to_id[parent_ref], code_to_id[child_ref]) in existing_links:
                _add_issue(plan, "Lỗi", PARENT_SHEET, row, "", "Quan hệ cha/mẹ-con này đã tồn tại trong hệ thống.")
        if parent_ref in resolved and not resolved[parent_ref].can_add_children:
            _add_issue(
                plan, "Lỗi", PARENT_SHEET, row, "Mã cha/mẹ",
                "Theo quy tắc cây hiện tại, người này không thể được thêm con.",
            )
        if child_ref and parent_ref in resolved:
            child_key = plan.existing_refs.get(child_ref, child_ref)
            parent = resolved[parent_ref]
            if parent.gender in (Person.Gender.MALE, Person.Gender.FEMALE):
                slot = (child_key, parent.gender)
                used_types = parent_slots.setdefault(slot, [])
                role = "cha" if parent.gender == Person.Gender.MALE else "mẹ"
                if relationship_type in used_types:
                    relationship_label = (
                        "ruột"
                        if relationship_type == ParentChild.RelationshipType.BIOLOGICAL
                        else "nuôi"
                    )
                    _add_issue(
                        plan,
                        "Lỗi",
                        PARENT_SHEET,
                        row,
                        "Loại quan hệ",
                        f"Một người chỉ có thể có một {role} {relationship_label}.",
                    )
                elif len(used_types) >= 2:
                    _add_issue(
                        plan,
                        "Lỗi",
                        PARENT_SHEET,
                        row,
                        "Mã người con",
                        f"Một người chỉ có thể có tối đa một {role} ruột và một {role} nuôi.",
                    )
                used_types.append(relationship_type)
        plan.parents.append(
            ParentInput(row, parent_ref, child_ref, relationship_type)
        )

    adjacency = {}
    for parent_id, child_id in ParentChild.objects.values_list("parent_id", "child_id"):
        adjacency.setdefault(str(parent_id), []).append(str(child_id))
    for link in plan.parents:
        parent_key = plan.existing_refs.get(link.parent_ref, link.parent_ref)
        child_key = plan.existing_refs.get(link.child_ref, link.child_ref)
        adjacency.setdefault(parent_key, []).append(child_key)
        adjacency.setdefault(child_key, [])
    visiting, visited = set(), set()

    def visit(node):
        if node in visiting:
            return True
        if node in visited:
            return False
        visiting.add(node)
        if any(visit(child) for child in adjacency.get(node, [])):
            return True
        visiting.remove(node)
        visited.add(node)
        return False

    if any(visit(node) for node in list(adjacency)):
        _add_issue(
            plan, "Lỗi", PARENT_SHEET, 1, "",
            "Các quan hệ cha/mẹ-con sẽ tạo vòng lặp trong cây gia phả.",
        )


def _parse_marriages(workbook, plan, resolved):
    seen = set()
    existing_pairs = {
        frozenset((str(first), str(second)))
        for first, second in Marriage.objects.values_list("spouse_one_id", "spouse_two_id")
    }
    used_orders = {}
    for marriage in Marriage.objects.select_related("spouse_one", "spouse_two"):
        if marriage.husband:
            used_orders.setdefault(str(marriage.husband.pk), set()).add(marriage.wife_order)

    for row, values in _records(workbook, MARRIAGE_SHEET, MARRIAGE_HEADERS, plan):
        first_ref = _code(values["Mã người 1"])
        second_ref = _code(values["Mã người 2"])
        for column, reference in (("Mã người 1", first_ref), ("Mã người 2", second_ref)):
            if not reference:
                _add_issue(plan, "Lỗi", MARRIAGE_SHEET, row, column, "Không được để trống.")
            elif reference not in resolved:
                _add_issue(plan, "Lỗi", MARRIAGE_SHEET, row, column, "Mã người không tồn tại trong file hoặc Danh mục.")
        pair = frozenset((first_ref, second_ref))
        if first_ref and first_ref == second_ref:
            _add_issue(plan, "Lỗi", MARRIAGE_SHEET, row, "Mã người 2", "Một người không thể kết hôn với chính mình.")
        if pair in seen:
            _add_issue(plan, "Lỗi", MARRIAGE_SHEET, row, "", "Quan hệ vợ/chồng bị trùng trong file.")
        seen.add(pair)
        database_pair = frozenset(
            (plan.existing_refs.get(first_ref, first_ref), plan.existing_refs.get(second_ref, second_ref))
        )
        if database_pair in existing_pairs:
            _add_issue(plan, "Lỗi", MARRIAGE_SHEET, row, "", "Quan hệ vợ/chồng này đã tồn tại trong hệ thống.")
        start_year = _parse_integer(plan, MARRIAGE_SHEET, row, "Năm bắt đầu", values["Năm bắt đầu"])
        end_year = _parse_integer(plan, MARRIAGE_SHEET, row, "Năm kết thúc", values["Năm kết thúc"])
        if start_year and end_year and end_year < start_year:
            _add_issue(plan, "Lỗi", MARRIAGE_SHEET, row, "Năm kết thúc", "Năm kết thúc không thể nhỏ hơn năm bắt đầu.")
        requested_order = _parse_integer(
            plan, MARRIAGE_SHEET, row, "Thứ bậc người vợ", values["Thứ bậc người vợ"], 1, 200
        )
        wife_order = requested_order or 1
        if first_ref in resolved and second_ref in resolved:
            first, second = resolved[first_ref], resolved[second_ref]
            if first.is_clan_member == second.is_clan_member:
                _add_issue(
                    plan,
                    "Lỗi",
                    MARRIAGE_SHEET,
                    row,
                    "",
                    "Quan hệ vợ/chồng phải gồm đúng một người thuộc dòng họ và một người ngoài dòng họ.",
                )
            if {first.gender, second.gender} == {Person.Gender.MALE, Person.Gender.FEMALE}:
                husband_ref = first_ref if first.gender == Person.Gender.MALE else second_ref
                husband_key = plan.existing_refs.get(husband_ref, husband_ref)
                used = used_orders.setdefault(husband_key, set())
                if requested_order is None:
                    wife_order = 1
                    while wife_order in used:
                        wife_order += 1
                elif wife_order in used:
                    _add_issue(
                        plan, "Lỗi", MARRIAGE_SHEET, row, "Thứ bậc người vợ",
                        "Thứ bậc người vợ bị trùng đối với cùng một người chồng.",
                    )
                used.add(wife_order)
        plan.marriages.append(
            MarriageInput(row, first_ref, second_ref, start_year, end_year, wife_order)
        )


def _add_duplicate_warnings(plan):
    existing = list(Person.objects.filter(deleted_at__isnull=True))
    previous = []
    for person_input in plan.people:
        name_key = _normalized(person_input.values["full_name"])
        year = person_input.values["birth_year"]
        if not name_key:
            continue
        for person in existing:
            if _normalized(person.full_name) == name_key and (not year or person.birth_year == year):
                _add_issue(
                    plan, "Cảnh báo", PEOPLE_SHEET, person_input.row, "Họ và tên",
                    f"Có thể trùng với người hiện có: {person.full_name} ({person.birth_year or 'chưa rõ năm sinh'}).",
                )
                break
        if any(other_name == name_key and (not year or other_year == year) for other_name, other_year in previous):
            _add_issue(
                plan, "Cảnh báo", PEOPLE_SHEET, person_input.row, "Họ và tên",
                "Có thể trùng với một người khác trong cùng file.",
            )
        previous.append((name_key, year))


def inspect_import_workbook(data):
    plan = ImportPlan()
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries = archive.infolist()
            if len(entries) > 500 or sum(entry.file_size for entry in entries) > 50 * 1024 * 1024:
                raise ExcelImportError("File Excel quá phức tạp hoặc vượt giới hạn giải nén 50 MB.")
            if any(entry.flag_bits & 0x1 for entry in entries):
                raise ExcelImportError("Không hỗ trợ file Excel được mã hóa bằng mật khẩu.")
    except zipfile.BadZipFile as exc:
        raise ExcelImportError("Không thể đọc tệp Excel. Hãy dùng đúng mẫu .xlsx của ứng dụng.") from exc
    try:
        workbook = load_workbook(io.BytesIO(data), data_only=False, read_only=False)
    except Exception as exc:
        raise ExcelImportError("Không thể đọc tệp Excel. Hãy dùng đúng mẫu .xlsx của ứng dụng.") from exc
    if GUIDE_SHEET not in workbook.sheetnames:
        _add_issue(plan, "Lỗi", GUIDE_SHEET, 1, "", "Thiếu sheet Hướng dẫn.")
    else:
        guide = workbook[GUIDE_SHEET]
        if guide["A2"].value != "Phiên bản mẫu" or str(guide["B2"].value) != IMPORT_SCHEMA_VERSION:
            _add_issue(plan, "Lỗi", GUIDE_SHEET, 2, "", "Phiên bản mẫu Excel không được hỗ trợ.")
    _load_existing_refs(workbook, plan)
    _parse_people(workbook, plan)
    resolved = _resolve_people_for_validation(plan)
    _parse_parents(workbook, plan, resolved)
    _parse_marriages(workbook, plan, resolved)
    _add_duplicate_warnings(plan)

    active_count = Person.objects.filter(deleted_at__isnull=True).count()
    if active_count + len(plan.people) > MAX_PEOPLE:
        _add_issue(
            plan, "Lỗi", PEOPLE_SHEET, 1, "",
            f"Sau khi nhập, cây sẽ vượt giới hạn {MAX_PEOPLE} người.",
        )
    if not plan.people and not plan.parents and not plan.marriages:
        _add_issue(plan, "Lỗi", PEOPLE_SHEET, 2, "", "File chưa có dữ liệu để nhập.")
    return plan


def create_issue_report_bytes(issues):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Báo cáo lỗi"
    headers = ["Mức độ", "Sheet", "Dòng", "Cột", "Nội dung"]
    dark_fill = PatternFill("solid", fgColor="7A2929")
    for index, (header, width) in enumerate(zip(headers, [14, 22, 10, 24, 80]), start=1):
        cell = sheet.cell(1, index, header)
        cell.fill = dark_fill
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center")
        sheet.column_dimensions[cell.column_letter].width = width
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = f"A1:E{max(2, len(issues) + 1)}"
    for row, issue in enumerate(issues, start=2):
        values = [issue["level"], issue["sheet"], issue["row"], issue["column"], issue["message"]]
        for column, value in enumerate(values, start=1):
            sheet.cell(row, column, value)
        if issue["level"] == "Lỗi":
            sheet.cell(row, 1).fill = PatternFill("solid", fgColor="F4CCCC")
        else:
            sheet.cell(row, 1).fill = PatternFill("solid", fgColor="FFF2CC")
        sheet.cell(row, 5).alignment = Alignment(wrap_text=True, vertical="top")
    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()


def import_workbook(data):
    with transaction.atomic():
        plan = inspect_import_workbook(data)
        if plan.has_errors:
            raise ExcelImportError("File Excel có lỗi; dữ liệu chưa được nhập.")

        people_by_ref = {}
        for reference, person_id in plan.existing_refs.items():
            person = Person.objects.filter(pk=person_id, deleted_at__isnull=True).first()
            if person:
                people_by_ref[reference] = person
        for person_input in plan.people:
            person = Person(**person_input.values)
            person.full_clean()
            person.save()
            people_by_ref[person_input.code] = person

        for link in plan.parents:
            ParentChild.objects.create(
                parent=people_by_ref[link.parent_ref],
                child=people_by_ref[link.child_ref],
                relationship_type=link.relationship_type,
            )
        for link in plan.marriages:
            Marriage.objects.create(
                spouse_one=people_by_ref[link.first_ref],
                spouse_two=people_by_ref[link.second_ref],
                start_year=link.start_year,
                end_year=link.end_year,
                wife_order=link.wife_order,
            )

        settings = ClanSettings.load()
        if not settings.root_person_id and plan.root_code:
            settings.root_person = people_by_ref[plan.root_code]
            settings.save(update_fields=["root_person"])

        return plan.preview
