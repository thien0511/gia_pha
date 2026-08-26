from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from genealogy.models import Account, Marriage, ParentChild, Person
from genealogy.services.backup import create_backup_bytes, inspect_backup, restore_backup


class Command(BaseCommand):
    help = "Worker noi bo cho dien tap backup tren co so du lieu tam."

    def add_arguments(self, parser):
        parser.add_argument("--backup", required=True)
        parser.add_argument("--operator-phone", required=True)

    def handle(self, *args, **options):
        backup_path = Path(options["backup"])
        if not backup_path.is_file():
            raise CommandError("Backup fixture does not exist")
        payload = backup_path.read_bytes()
        before = inspect_backup(payload)
        operator = Account.objects.create_user(
            phone_number=options["operator_phone"],
            password="918273",
            first_name="Rehearsal admin",
            role=Account.Role.ADMIN,
            is_staff=True,
        )
        restored = restore_backup(payload, operator)
        actual = {
            "People": Person.objects.count(),
            "ParentChild": ParentChild.objects.count(),
            "Marriages": Marriage.objects.count(),
            "Accounts": Account.objects.count(),
            "Photos": Person.objects.exclude(photo="").count(),
        }
        for key, expected in restored["counts"].items():
            if actual[key] != expected:
                raise CommandError(f"Count mismatch {key}: expected {expected}, got {actual[key]}")
        after = inspect_backup(create_backup_bytes())
        if before["counts"] != after["counts"]:
            raise CommandError("Round-trip export counts changed")
        self.stdout.write("[PASS] Isolated backup restore and re-export round-trip")
