import io
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.files.storage import default_storage
from django.test import TestCase, override_settings
from django.urls import reverse
from openpyxl import load_workbook

from genealogy.constants import MAX_PEOPLE
from genealogy.models import Account, ClanSettings, Marriage, ParentChild, Person
from genealogy.services.excel_import import (
    GUIDE_SHEET,
    LOOKUP_SHEET,
    MARRIAGE_SHEET,
    PARENT_SHEET,
    PEOPLE_SHEET,
    create_import_template_bytes,
    import_workbook,
    inspect_import_workbook,
)


def workbook_bytes(workbook):
    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()


def fill_valid_family_template(payload):
    workbook = load_workbook(io.BytesIO(payload))
    people = workbook[PEOPLE_SHEET]
    people.append([]) if people.max_row < 2 else None
    rows = [
        ["P001", "Nguyễn Văn Tổ", "", "Nam", "Có", "", "", 1920, "", "", "", "", "", "Âm lịch", "Không", "", "", "", "Có"],
        ["P002", "Trần Thị Bà", "", "Nữ", "Không", "", "", 1925, "", "", "", "", "", "Âm lịch", "Không", "", "", "", "Không"],
        ["P003", "Nguyễn Văn Con", "", "Nam", "Có", "", "", 1950, "", "", "", "", "", "Âm lịch", "Không", "", "", "", "Không"],
    ]
    for row_number, values in enumerate(rows, start=2):
        for column, value in enumerate(values, start=1):
            people.cell(row_number, column, value)

    parents = workbook[PARENT_SHEET]
    for row_number, values in enumerate(
        [["P001", "P003", "Con ruột"], ["P002", "P003", "Con ruột"]],
        start=2,
    ):
        for column, value in enumerate(values, start=1):
            parents.cell(row_number, column, value)

    marriage = workbook[MARRIAGE_SHEET]
    values = ["P001", "P002", 1945, "", 1]
    for column, value in enumerate(values, start=1):
        marriage.cell(2, column, value)
    return workbook


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ExcelImportServiceTests(TestCase):
    def test_template_has_guidance_data_sheets_and_existing_references(self):
        existing = Person.objects.create(full_name="Người hiện có", birth_year=1940)

        workbook = load_workbook(io.BytesIO(create_import_template_bytes(include_existing=True)))

        self.assertEqual(
            workbook.sheetnames,
            [GUIDE_SHEET, PEOPLE_SHEET, PARENT_SHEET, MARRIAGE_SHEET, LOOKUP_SHEET],
        )
        self.assertEqual(workbook[GUIDE_SHEET]["B2"].value, "1")
        self.assertEqual(workbook[LOOKUP_SHEET]["A2"].value, "HT001")
        self.assertEqual(workbook[LOOKUP_SHEET]["D2"].value, str(existing.pk))
        self.assertTrue(workbook[PEOPLE_SHEET].data_validations.count)
        self.assertEqual(
            workbook[PEOPLE_SHEET].auto_filter.ref,
            f"A1:S{MAX_PEOPLE + 1}",
        )

    def test_valid_workbook_imports_people_relationships_and_root(self):
        workbook = fill_valid_family_template(create_import_template_bytes(False))
        payload = workbook_bytes(workbook)

        plan = inspect_import_workbook(payload)
        self.assertFalse(plan.has_errors, plan.issues)
        result = import_workbook(payload)

        self.assertEqual(result["counts"], {"people": 3, "parents": 2, "marriages": 1})
        self.assertEqual(Person.objects.count(), 3)
        child = Person.objects.get(full_name="Nguyễn Văn Con")
        self.assertEqual(child.parent_links.count(), 2)
        self.assertEqual(Marriage.objects.get().wife_order, 1)
        self.assertEqual(ClanSettings.load().root_person.full_name, "Nguyễn Văn Tổ")

    def test_template_can_link_new_person_to_existing_reference(self):
        existing = Person.objects.create(
            full_name="Nguyễn Văn Cha", gender=Person.Gender.MALE, is_clan_member=True
        )
        workbook = load_workbook(io.BytesIO(create_import_template_bytes(True)))
        people = workbook[PEOPLE_SHEET]
        values = ["P001", "Nguyễn Văn Con", "", "Nam", "Có", "", "", 1990]
        for column, value in enumerate(values, start=1):
            people.cell(2, column, value)
        parents = workbook[PARENT_SHEET]
        for column, value in enumerate(["HT001", "P001", "Con ruột"], start=1):
            parents.cell(2, column, value)
        payload = workbook_bytes(workbook)

        plan = inspect_import_workbook(payload)
        self.assertFalse(plan.has_errors, plan.issues)
        import_workbook(payload)

        child = Person.objects.get(full_name="Nguyễn Văn Con")
        self.assertTrue(ParentChild.objects.filter(parent=existing, child=child).exists())

    def test_cycle_is_rejected_without_writing_any_data(self):
        workbook = fill_valid_family_template(create_import_template_bytes(False))
        parents = workbook[PARENT_SHEET]
        for column, value in enumerate(["P003", "P001", "Con ruột"], start=1):
            parents.cell(4, column, value)
        payload = workbook_bytes(workbook)

        plan = inspect_import_workbook(payload)

        self.assertTrue(plan.has_errors)
        self.assertTrue(any("vòng lặp" in issue["message"] for issue in plan.issues))
        with self.assertRaises(ValueError):
            import_workbook(payload)
        self.assertEqual(Person.objects.count(), 0)

    def test_two_biological_fathers_are_rejected(self):
        workbook = fill_valid_family_template(create_import_template_bytes(False))
        workbook[PEOPLE_SHEET]["D3"] = "Nam"
        workbook[PEOPLE_SHEET]["E3"] = "Có"
        for column in range(1, 6):
            workbook[MARRIAGE_SHEET].cell(2, column, None)

        plan = inspect_import_workbook(workbook_bytes(workbook))

        self.assertTrue(plan.has_errors)
        self.assertTrue(
            any("một cha ruột" in issue["message"] for issue in plan.issues)
        )

    def test_marriage_between_two_clan_members_is_rejected(self):
        workbook = fill_valid_family_template(create_import_template_bytes(False))
        workbook[PEOPLE_SHEET]["E3"] = "Có"

        plan = inspect_import_workbook(workbook_bytes(workbook))

        self.assertTrue(plan.has_errors)
        self.assertTrue(
            any(
                "đúng một người thuộc dòng họ" in issue["message"]
                for issue in plan.issues
            )
        )

    def test_duplicate_name_is_warning_not_automatic_merge(self):
        Person.objects.create(full_name="Nguyễn Văn Tổ", birth_year=1920)
        workbook = load_workbook(io.BytesIO(create_import_template_bytes(False)))
        values = ["P001", "Nguyễn Văn Tổ", "", "Nam", "Có", "", "", 1920]
        for column, value in enumerate(values, start=1):
            workbook[PEOPLE_SHEET].cell(2, column, value)
        payload = workbook_bytes(workbook)

        plan = inspect_import_workbook(payload)

        self.assertFalse(plan.has_errors)
        self.assertTrue(any(issue["level"] == "Cảnh báo" for issue in plan.issues))
        import_workbook(payload)
        self.assertEqual(Person.objects.filter(full_name="Nguyễn Văn Tổ").count(), 2)

    def test_blank_wife_order_uses_next_available_order(self):
        husband = Person.objects.create(full_name="Nguyễn Văn Chồng", gender=Person.Gender.MALE)
        first_wife = Person.objects.create(
            full_name="Trần Thị Cả", gender=Person.Gender.FEMALE, is_clan_member=False
        )
        Marriage.objects.create(spouse_one=husband, spouse_two=first_wife, wife_order=1)
        workbook = load_workbook(io.BytesIO(create_import_template_bytes(True)))
        values = ["P001", "Lê Thị Hai", "", "Nữ", "Không"]
        for column, value in enumerate(values, start=1):
            workbook[PEOPLE_SHEET].cell(2, column, value)
        for column, value in enumerate(["HT001", "P001"], start=1):
            workbook[MARRIAGE_SHEET].cell(2, column, value)
        payload = workbook_bytes(workbook)

        plan = inspect_import_workbook(payload)
        self.assertFalse(plan.has_errors, plan.issues)
        self.assertEqual(plan.marriages[0].wife_order, 2)
        import_workbook(payload)
        self.assertTrue(
            Marriage.objects.filter(spouse_one=husband, wife_order=2).exists()
        )

    def test_formula_in_data_cell_is_rejected(self):
        workbook = load_workbook(io.BytesIO(create_import_template_bytes(False)))
        workbook[PEOPLE_SHEET]["A2"] = "P001"
        workbook[PEOPLE_SHEET]["B2"] = '="Nguyễn Văn A"'
        workbook[PEOPLE_SHEET]["D2"] = "Nam"
        workbook[PEOPLE_SHEET]["E2"] = "Có"

        plan = inspect_import_workbook(workbook_bytes(workbook))

        self.assertTrue(plan.has_errors)
        self.assertTrue(any("công thức" in issue["message"] for issue in plan.issues))


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ExcelImportViewTests(TestCase):
    def setUp(self):
        self.media_directory = tempfile.TemporaryDirectory()
        self.override = override_settings(MEDIA_ROOT=self.media_directory.name)
        self.override.enable()
        self.addCleanup(self.override.disable)
        self.addCleanup(self.media_directory.cleanup)
        self.admin = Account.objects.create_user(
            phone_number="0987000000", password="654321", role=Account.Role.ADMIN
        )
        self.viewer = Account.objects.create_user(
            phone_number="0912000000", password="123456"
        )

    def test_only_admin_can_open_import_page(self):
        self.client.force_login(self.viewer)
        response = self.client.get(reverse("genealogy:excel_import_manage"))
        self.assertRedirects(response, reverse("genealogy:home"))

    def test_admin_can_download_template_preview_and_confirm_import(self):
        self.client.force_login(self.admin)
        template_response = self.client.get(
            reverse("genealogy:download_excel_import_template"), {"mode": "blank"}
        )
        self.assertEqual(template_response.status_code, 200)
        workbook = fill_valid_family_template(template_response.content)
        payload = workbook_bytes(workbook)

        upload_response = self.client.post(
            reverse("genealogy:excel_import_manage"),
            {
                "action": "upload",
                "excel_file": SimpleUploadedFile(
                    "gia-pha.xlsx",
                    payload,
                    content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                ),
            },
        )
        self.assertEqual(upload_response.status_code, 200)
        self.assertFalse(upload_response.context["preview"]["has_errors"])
        self.assertContains(upload_response, "Xác nhận nhập dữ liệu")

        confirm_response = self.client.post(
            reverse("genealogy:excel_import_manage"), {"action": "confirm"}
        )
        self.assertRedirects(confirm_response, reverse("genealogy:admin_family"))
        self.assertEqual(Person.objects.count(), 3)
        _, backup_files = default_storage.listdir("backups")
        self.assertEqual(len(backup_files), 1)

    def test_invalid_upload_offers_report_and_cannot_be_confirmed(self):
        self.client.force_login(self.admin)
        workbook = load_workbook(io.BytesIO(create_import_template_bytes(False)))
        workbook[PEOPLE_SHEET]["A2"] = "P001"
        payload = workbook_bytes(workbook)

        response = self.client.post(
            reverse("genealogy:excel_import_manage"),
            {
                "action": "upload",
                "excel_file": SimpleUploadedFile("loi.xlsx", payload),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["preview"]["has_errors"])
        self.assertContains(response, "Tải báo cáo kiểm tra")
        self.assertNotContains(response, "Xác nhận nhập dữ liệu")
        report = self.client.get(reverse("genealogy:download_excel_import_report"))
        self.assertEqual(report.status_code, 200)
        report.close()
        self.assertEqual(Person.objects.count(), 0)
