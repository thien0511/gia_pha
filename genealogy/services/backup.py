import io
import posixpath
import uuid
import zipfile
from datetime import datetime
from pathlib import PurePosixPath

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from openpyxl import Workbook, load_workbook

from genealogy.constants import MAX_PEOPLE
from genealogy.models import Account, ClanSettings, Marriage, ParentChild, Person


SCHEMA_VERSION = "3"
SUPPORTED_SCHEMA_VERSIONS = {"1", "2", SCHEMA_VERSION}
WORKBOOK_NAME = "gia_pha.xlsx"
REQUIRED_SHEETS = {"Metadata", "People", "ParentChild", "Marriages", "Accounts", "Photos"}
PERSON_FIELDS = [
    "id", "full_name", "familiar_name", "gender", "photo", "birth_day", "birth_month",
    "birth_year", "death_day", "death_month", "death_year", "memorial_day",
    "memorial_month", "memorial_calendar", "memorial_is_leap_month", "hometown",
    "residence", "biography", "is_clan_member", "deleted_at",
]


class BackupError(ValueError):
    pass


def _iso(value):
    return value.isoformat() if value else ""


def _sheet_rows(sheet):
    rows = list(sheet.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [str(value) if value is not None else "" for value in rows[0]]
    return [dict(zip(headers, row)) for row in rows[1:] if any(value is not None for value in row)]


def _safe_archive_names(archive):
    for info in archive.infolist():
        name = info.filename.replace("\\", "/")
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts or name.startswith("/"):
            raise BackupError("Gói backup chứa đường dẫn không an toàn.")


def create_backup_bytes():
    workbook = Workbook()
    workbook.remove(workbook.active)
    settings = ClanSettings.load()

    metadata = workbook.create_sheet("Metadata")
    metadata.append(["key", "value"])
    metadata.append(["schema_version", SCHEMA_VERSION])
    metadata.append(["exported_at", timezone.now().isoformat()])
    metadata.append(["clan_name", settings.clan_name])
    metadata.append(["root_person_id", str(settings.root_person_id or "")])

    people_sheet = workbook.create_sheet("People")
    people_sheet.append(PERSON_FIELDS)
    for person in Person.objects.all().order_by("created_at"):
        row = []
        for field in PERSON_FIELDS:
            value = getattr(person, field)
            if field == "id":
                value = str(value)
            elif field == "photo":
                value = value.name if value else ""
            elif field == "deleted_at":
                value = _iso(value)
            row.append(value)
        people_sheet.append(row)

    parent_sheet = workbook.create_sheet("ParentChild")
    parent_sheet.append(["parent_id", "child_id", "relationship_type"])
    for link in ParentChild.objects.all():
        parent_sheet.append([
            str(link.parent_id),
            str(link.child_id),
            link.relationship_type,
        ])

    marriage_sheet = workbook.create_sheet("Marriages")
    marriage_sheet.append(
        ["spouse_one_id", "spouse_two_id", "start_year", "end_year", "wife_order"]
    )
    for marriage in Marriage.objects.all():
        marriage_sheet.append([
            str(marriage.spouse_one_id), str(marriage.spouse_two_id),
            marriage.start_year, marriage.end_year, marriage.wife_order,
        ])

    account_sheet = workbook.create_sheet("Accounts")
    account_sheet.append(["phone_number", "first_name", "last_name", "role", "is_active", "linked_person_id"])
    for account in Account.objects.all():
        account_sheet.append([
            account.phone_number, account.first_name, account.last_name, account.role,
            account.is_active, str(account.linked_person_id or ""),
        ])

    photo_sheet = workbook.create_sheet("Photos")
    photo_sheet.append(["person_id", "storage_path", "archive_path"])

    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for person in Person.objects.exclude(photo=""):
            if not person.photo or not default_storage.exists(person.photo.name):
                continue
            extension = posixpath.splitext(person.photo.name)[1].lower() or ".jpg"
            archive_path = f"photos/{person.pk}{extension}"
            with default_storage.open(person.photo.name, "rb") as source:
                archive.writestr(archive_path, source.read())
            photo_sheet.append([str(person.pk), person.photo.name, archive_path])

        # Ghi workbook sau khi sheet Photos đã đủ dữ liệu.
        workbook_buffer = io.BytesIO()
        workbook.save(workbook_buffer)
        archive.writestr(WORKBOOK_NAME, workbook_buffer.getvalue())
    return output.getvalue()


def inspect_backup(data):
    try:
        with zipfile.ZipFile(io.BytesIO(data), "r") as archive:
            _safe_archive_names(archive)
            if WORKBOOK_NAME not in archive.namelist():
                raise BackupError(f"Không tìm thấy {WORKBOOK_NAME} trong gói backup.")
            workbook = load_workbook(io.BytesIO(archive.read(WORKBOOK_NAME)), read_only=True, data_only=True)
            missing = REQUIRED_SHEETS.difference(workbook.sheetnames)
            if missing:
                raise BackupError("Gói backup thiếu sheet: " + ", ".join(sorted(missing)))
            metadata = {row[0]: row[1] for row in workbook["Metadata"].iter_rows(min_row=2, values_only=True) if row[0]}
            backup_schema_version = str(metadata.get("schema_version"))
            if backup_schema_version not in SUPPORTED_SCHEMA_VERSIONS:
                raise BackupError("Phiên bản backup chưa được hỗ trợ.")
            counts = {name: len(_sheet_rows(workbook[name])) for name in REQUIRED_SHEETS if name != "Metadata"}
            if counts["People"] > MAX_PEOPLE or counts["Accounts"] > 10 or counts["Photos"] > 200:
                raise BackupError(
                    f"Gói backup vượt giới hạn {MAX_PEOPLE} người, "
                    "10 tài khoản hoặc 200 ảnh của MVP."
                )
            photo_people = set()
            for photo in _sheet_rows(workbook["Photos"]):
                archive_path = str(photo.get("archive_path") or "")
                storage_path = str(photo.get("storage_path") or "")
                person_id = str(photo.get("person_id") or "")
                if (
                    archive_path not in archive.namelist()
                    or not storage_path.startswith("people/")
                    or person_id in photo_people
                    or archive.getinfo(archive_path).file_size > 5 * 1024 * 1024
                ):
                    raise BackupError("Thông tin ảnh trong gói backup không hợp lệ.")
                photo_people.add(person_id)
            return {
                "schema_version": backup_schema_version,
                "clan_name": metadata.get("clan_name") or "Gia phả dòng họ",
                "exported_at": metadata.get("exported_at") or "",
                "counts": counts,
            }
    except (zipfile.BadZipFile, KeyError, OSError, ValueError) as exc:
        if isinstance(exc, BackupError):
            raise
        raise BackupError("Không thể đọc gói backup.") from exc


def _validate_relationship_rows(people_rows, parent_rows, marriage_rows, account_rows):
    person_ids = [str(row.get("id")) for row in people_rows]
    if len(person_ids) != len(set(person_ids)) or any(value in ("", "None") for value in person_ids):
        raise BackupError("Danh sách thành viên có mã trùng hoặc bị thiếu.")
    known = set(person_ids)
    adjacency = {person_id: [] for person_id in known}
    seen_parent_links = set()
    for row in parent_rows:
        parent, child = str(row.get("parent_id")), str(row.get("child_id"))
        if parent not in known or child not in known or parent == child:
            raise BackupError("Quan hệ cha–con tham chiếu thành viên không hợp lệ.")
        if (parent, child) in seen_parent_links:
            raise BackupError("Gói backup có quan hệ cha–con trùng.")
        relationship_type = (
            row.get("relationship_type") or ParentChild.RelationshipType.BIOLOGICAL
        )
        if relationship_type not in ParentChild.RelationshipType.values:
            raise BackupError("Loại quan hệ cha–con trong gói backup không hợp lệ.")
        seen_parent_links.add((parent, child))
        adjacency[parent].append(child)
    visiting, visited = set(), set()

    def visit(person_id):
        if person_id in visiting:
            raise BackupError("Gói backup có vòng lặp trong cây gia phả.")
        if person_id in visited:
            return
        visiting.add(person_id)
        for child_id in adjacency[person_id]:
            visit(child_id)
        visiting.remove(person_id)
        visited.add(person_id)

    for person_id in known:
        visit(person_id)

    seen_marriages = set()
    genders = {str(row.get("id")): row.get("gender") for row in people_rows}
    used_wife_orders = {}
    for row in marriage_rows:
        first, second = str(row.get("spouse_one_id")), str(row.get("spouse_two_id"))
        pair = frozenset((first, second))
        if first not in known or second not in known or first == second or pair in seen_marriages:
            raise BackupError("Quan hệ vợ/chồng trong gói backup không hợp lệ hoặc bị trùng.")
        seen_marriages.add(pair)
        if {genders[first], genders[second]} == {Person.Gender.MALE, Person.Gender.FEMALE}:
            husband_id = first if genders[first] == Person.Gender.MALE else second
            raw_order = row.get("wife_order")
            if raw_order in (None, ""):
                continue
            try:
                wife_order = int(raw_order)
            except (TypeError, ValueError) as exc:
                raise BackupError("Thứ bậc người vợ trong gói backup không hợp lệ.") from exc
            if wife_order < 1 or wife_order in used_wife_orders.setdefault(husband_id, set()):
                raise BackupError("Thứ bậc người vợ trong gói backup bị trùng hoặc không hợp lệ.")
            used_wife_orders[husband_id].add(wife_order)

    linked_people = [str(row.get("linked_person_id")) for row in account_rows if row.get("linked_person_id")]
    if any(person_id not in known for person_id in linked_people) or len(linked_people) != len(set(linked_people)):
        raise BackupError("Liên kết tài khoản và thành viên không hợp lệ.")


def _wife_orders_for_restore(people_rows, marriage_rows):
    genders = {str(row.get("id")): row.get("gender") for row in people_rows}
    used_orders = {}
    for row in marriage_rows:
        first = str(row.get("spouse_one_id"))
        second = str(row.get("spouse_two_id"))
        raw_order = row.get("wife_order")
        if (
            raw_order not in (None, "")
            and {genders[first], genders[second]}
            == {Person.Gender.MALE, Person.Gender.FEMALE}
        ):
            husband_id = first if genders[first] == Person.Gender.MALE else second
            used_orders.setdefault(husband_id, set()).add(int(raw_order))
    result = []
    for row in marriage_rows:
        first = str(row.get("spouse_one_id"))
        second = str(row.get("spouse_two_id"))
        raw_order = row.get("wife_order")
        if {genders[first], genders[second]} != {Person.Gender.MALE, Person.Gender.FEMALE}:
            result.append(int(raw_order or 1))
            continue
        husband_id = first if genders[first] == Person.Gender.MALE else second
        used = used_orders.setdefault(husband_id, set())
        if raw_order not in (None, ""):
            wife_order = int(raw_order)
        else:
            wife_order = 1
            while wife_order in used:
                wife_order += 1
        used.add(wife_order)
        result.append(wife_order)
    return result


def restore_backup(data, operator):
    preview = inspect_backup(data)
    with zipfile.ZipFile(io.BytesIO(data), "r") as archive:
        workbook = load_workbook(io.BytesIO(archive.read(WORKBOOK_NAME)), data_only=True)
        metadata = {row[0]: row[1] for row in workbook["Metadata"].iter_rows(min_row=2, values_only=True) if row[0]}
        people_rows = _sheet_rows(workbook["People"])
        parent_rows = _sheet_rows(workbook["ParentChild"])
        marriage_rows = _sheet_rows(workbook["Marriages"])
        account_rows = _sheet_rows(workbook["Accounts"])
        photo_rows = _sheet_rows(workbook["Photos"])
        photo_payloads = [(row, archive.read(row["archive_path"])) for row in photo_rows]

    _validate_relationship_rows(people_rows, parent_rows, marriage_rows, account_rows)
    wife_orders = _wife_orders_for_restore(people_rows, marriage_rows)
    known_person_ids = {str(row.get("id")) for row in people_rows}
    if any(str(row.get("person_id")) not in known_person_ids for row in photo_rows):
        raise BackupError("Danh sách ảnh tham chiếu thành viên không tồn tại.")

    operator_phone = operator.phone_number
    operator_password = operator.password
    staged_paths = []
    restore_token = uuid.uuid4().hex
    try:
        with transaction.atomic():
            Account.objects.update(linked_person=None)
            Account.objects.exclude(pk=operator.pk).delete()
            Person.objects.all().delete()

            people = []
            for row in people_rows:
                values = {field: row.get(field) for field in PERSON_FIELDS}
                values["id"] = str(values["id"])
                for text_field in ("familiar_name", "hometown", "residence", "biography"):
                    values[text_field] = values.get(text_field) or ""
                # Ảnh được ghi vào đường dẫn staging duy nhất ở cuối giao dịch.
                values["photo"] = ""
                values["gender"] = values.get("gender") or Person.Gender.UNKNOWN
                values["memorial_calendar"] = values.get("memorial_calendar") or Person.CalendarType.LUNAR
                values["is_clan_member"] = bool(values.get("is_clan_member"))
                values["memorial_is_leap_month"] = bool(values.get("memorial_is_leap_month"))
                values["deleted_at"] = parse_datetime(values["deleted_at"]) if values.get("deleted_at") else None
                for nullable in ("birth_day", "birth_month", "birth_year", "death_day", "death_month", "death_year", "memorial_day", "memorial_month"):
                    values[nullable] = values.get(nullable) or None
                people.append(Person(**values))
            Person.objects.bulk_create(people)
            people_by_id = {str(person.pk): person for person in Person.objects.all()}

            ParentChild.objects.bulk_create([
                ParentChild(
                    parent=people_by_id[str(row["parent_id"])],
                    child=people_by_id[str(row["child_id"])],
                    relationship_type=(
                        row.get("relationship_type")
                        or ParentChild.RelationshipType.BIOLOGICAL
                    ),
                )
                for row in parent_rows
            ])
            Marriage.objects.bulk_create([
                Marriage(
                    spouse_one=people_by_id[str(row["spouse_one_id"])],
                    spouse_two=people_by_id[str(row["spouse_two_id"])],
                    start_year=row.get("start_year") or None,
                    end_year=row.get("end_year") or None,
                    wife_order=wife_orders[index],
                ) for index, row in enumerate(marriage_rows)
            ])

            restored_operator = Account.objects.get(pk=operator.pk)
            restored_operator.linked_person = None
            account_phones = set()
            for row in account_rows:
                phone = str(row["phone_number"])
                account_phones.add(phone)
                linked = people_by_id.get(str(row.get("linked_person_id") or ""))
                if phone == operator_phone:
                    account = restored_operator
                    account.password = operator_password
                    account.role = Account.Role.ADMIN
                    account.is_staff = True
                else:
                    account = Account(phone_number=phone)
                    account.set_unusable_password()
                    account.role = row.get("role") or Account.Role.VIEWER
                account.first_name = row.get("first_name") or ""
                account.last_name = row.get("last_name") or ""
                account.is_active = bool(row.get("is_active"))
                account.linked_person = linked
                account.save()
            if operator_phone not in account_phones:
                restored_operator.role = Account.Role.ADMIN
                restored_operator.is_staff = True
                restored_operator.is_active = True
                restored_operator.password = operator_password
                restored_operator.save()

            settings = ClanSettings.load()
            settings.clan_name = metadata.get("clan_name") or "Gia phả dòng họ"
            settings.root_person = people_by_id.get(str(metadata.get("root_person_id") or ""))
            settings.save()

            for row, payload in photo_payloads:
                person_id = str(row["person_id"])
                extension = posixpath.splitext(str(row["storage_path"]))[1].lower() or ".jpg"
                requested_path = f"people/restored-{restore_token}/{person_id}{extension}"
                saved_path = default_storage.save(requested_path, ContentFile(payload))
                staged_paths.append(saved_path)
                person = people_by_id[person_id]
                person.photo = saved_path
                person.save(update_fields=["photo"])
    except Exception:
        for staged_path in staged_paths:
            if default_storage.exists(staged_path):
                default_storage.delete(staged_path)
        raise
    return preview
