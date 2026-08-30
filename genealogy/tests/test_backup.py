import io
import tempfile
import uuid
import zipfile
from unittest.mock import patch

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.test import TestCase, override_settings
from openpyxl import load_workbook

from genealogy.constants import MAX_PEOPLE
from genealogy.models import Account, ClanSettings, Marriage, ParentChild, Person
from genealogy.services.backup import WORKBOOK_NAME, create_backup_bytes, inspect_backup, restore_backup


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class BackupTests(TestCase):
    def setUp(self):
        self.media_directory = tempfile.TemporaryDirectory()
        self.override = override_settings(MEDIA_ROOT=self.media_directory.name)
        self.override.enable()
        self.addCleanup(self.override.disable)
        self.addCleanup(self.media_directory.cleanup)

        self.parent = Person.objects.create(full_name="Nguyễn Văn Cha", gender=Person.Gender.MALE)
        self.child = Person.objects.create(full_name="Nguyễn Văn Con", birth_year=1990)
        ParentChild.objects.create(parent=self.parent, child=self.child)
        settings = ClanSettings.load()
        settings.clan_name = "Gia phả kiểm thử"
        settings.root_person = self.parent
        settings.save()
        self.admin = Account.objects.create_user(
            phone_number="0987000000", password="654321", role=Account.Role.ADMIN,
            linked_person=self.parent,
        )

    def test_backup_contains_versioned_workbook_without_password_hashes(self):
        payload = create_backup_bytes()
        preview = inspect_backup(payload)
        self.assertEqual(preview["counts"]["People"], 2)
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            workbook = load_workbook(io.BytesIO(archive.read(WORKBOOK_NAME)), data_only=True)
        headers = [cell.value for cell in workbook["Accounts"][1]]
        self.assertNotIn("password", headers)
        self.assertEqual(workbook["Metadata"][2][1].value, "3")

    def test_backup_round_trip_preserves_adoptive_relationship(self):
        link = ParentChild.objects.get(parent=self.parent, child=self.child)
        link.relationship_type = ParentChild.RelationshipType.ADOPTIVE
        link.save(update_fields=["relationship_type"])

        payload = create_backup_bytes()
        restore_backup(payload, self.admin)

        restored_link = ParentChild.objects.get(parent_id=self.parent.pk, child_id=self.child.pk)
        self.assertEqual(
            restored_link.relationship_type,
            ParentChild.RelationshipType.ADOPTIVE,
        )

    def test_backup_round_trip_preserves_wife_order(self):
        wife = Person.objects.create(
            full_name="Trần Thị Hai",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )
        Marriage.objects.create(
            spouse_one=self.parent,
            spouse_two=wife,
            wife_order=2,
        )
        payload = create_backup_bytes()

        restore_backup(payload, self.admin)

        self.assertEqual(Marriage.objects.get().wife_order, 2)

    def test_backup_round_trip_restores_people_and_relations(self):
        payload = create_backup_bytes()
        self.child.full_name = "Dữ liệu đã đổi"
        self.child.save()
        Person.objects.create(full_name="Người không thuộc backup")

        result = restore_backup(payload, self.admin)

        self.assertEqual(result["counts"]["People"], 2)
        self.assertEqual(Person.objects.count(), 2)
        restored_child = Person.objects.get(pk=self.child.pk)
        self.assertEqual(restored_child.full_name, "Nguyễn Văn Con")
        self.assertTrue(ParentChild.objects.filter(parent_id=self.parent.pk, child_id=self.child.pk).exists())
        self.assertTrue(Account.objects.get(pk=self.admin.pk).check_password("654321"))

    def test_capacity_round_trip_with_200_people_10_accounts_and_200_photos(self):
        extra_people = [Person(id=uuid.uuid4(), full_name=f"Thành viên {index:03d}") for index in range(198)]
        Person.objects.bulk_create(extra_people)
        tiny_png = (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
            b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\rIDAT\x08\xd7c\xf8"
            b"\xcf\xc0\xf0\x1f\x00\x05\x00\x01\xff\x89\x99=\x1d\x00\x00\x00\x00IEND\xaeB`\x82"
        )
        for person in Person.objects.all():
            storage_path = f"people/{person.pk}.png"
            default_storage.save(storage_path, ContentFile(tiny_png))
            person.photo = storage_path
            person.save(update_fields=["photo"])
        for index in range(9):
            account = Account(phone_number=f"+84910000{index:03d}", role=Account.Role.VIEWER)
            account.set_unusable_password()
            account.save()

        payload = create_backup_bytes()
        preview = inspect_backup(payload)
        self.assertEqual(preview["counts"]["People"], 200)
        self.assertEqual(preview["counts"]["Photos"], 200)
        self.assertEqual(preview["counts"]["Accounts"], 10)

        restore_backup(payload, self.admin)
        self.assertEqual(Person.objects.count(), 200)
        self.assertEqual(Account.objects.count(), 10)
        self.assertEqual(Person.objects.exclude(photo="").count(), 200)

    def test_backup_accepts_500_people(self):
        Person.objects.bulk_create(
            [
                Person(id=uuid.uuid4(), full_name=f"Thành viên {index:03d}")
                for index in range(MAX_PEOPLE - 2)
            ]
        )

        preview = inspect_backup(create_backup_bytes())

        self.assertEqual(preview["counts"]["People"], MAX_PEOPLE)

    def test_photo_write_failure_rolls_back_database_and_preserves_old_photo(self):
        old_path = default_storage.save("people/original.png", ContentFile(b"old-photo"))
        self.parent.photo = old_path
        self.parent.save(update_fields=["photo"])
        payload = create_backup_bytes()
        self.child.full_name = "Dữ liệu hiện tại phải được giữ"
        self.child.save(update_fields=["full_name"])

        with patch("genealogy.services.backup.default_storage.save", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                restore_backup(payload, self.admin)

        self.child.refresh_from_db()
        self.assertEqual(self.child.full_name, "Dữ liệu hiện tại phải được giữ")
        self.assertEqual(Person.objects.count(), 2)
        with default_storage.open(old_path, "rb") as source:
            self.assertEqual(source.read(), b"old-photo")
