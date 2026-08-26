import os
import subprocess
import sys
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from genealogy.models import Account
from genealogy.services.backup import create_backup_bytes, inspect_backup


class Command(BaseCommand):
    help = "Dien tap backup/restore trong SQLite va media tam, khong sua du lieu dang dung."

    def handle(self, *args, **options):
        operator = Account.objects.filter(role=Account.Role.ADMIN, is_active=True).first()
        if not operator:
            raise CommandError("Need at least one active administrator for rehearsal")
        with transaction.atomic():
            payload = create_backup_bytes()
            preview = inspect_backup(payload)

        with tempfile.TemporaryDirectory(prefix="gia-pha-rehearsal-") as temporary:
            temporary_path = Path(temporary)
            backup_path = temporary_path / "source.zip"
            database_path = temporary_path / "rehearsal.sqlite3"
            media_path = temporary_path / "media"
            backup_path.write_bytes(payload)
            environment = os.environ.copy()
            environment.update(
                {
                    "DJANGO_DB_PATH": str(database_path),
                    "DJANGO_MEDIA_ROOT": str(media_path),
                    "DJANGO_SECRET_KEY": "rehearsal-only-secret",
                    "PYTHONUTF8": "1",
                }
            )
            manage_py = str(settings.BASE_DIR / "manage.py")
            migrate = subprocess.run(
                [sys.executable, manage_py, "migrate", "--noinput"],
                cwd=settings.BASE_DIR,
                env=environment,
                capture_output=True,
                text=True,
                timeout=120,
            )
            if migrate.returncode:
                raise CommandError("Temporary migration failed:\n" + migrate.stderr[-2000:])
            worker = subprocess.run(
                [
                    sys.executable,
                    manage_py,
                    "rehearsal_worker",
                    "--backup",
                    str(backup_path),
                    "--operator-phone",
                    operator.phone_number,
                ],
                cwd=settings.BASE_DIR,
                env=environment,
                capture_output=True,
                text=True,
                timeout=180,
            )
            if worker.returncode:
                raise CommandError("Isolated restore failed:\n" + worker.stderr[-3000:])
            self.stdout.write(worker.stdout.strip())
            self.stdout.write(
                "[PASS] Live data was not modified; temporary rehearsal "
                f"people={preview['counts']['People']}, accounts={preview['counts']['Accounts']}, "
                f"photos={preview['counts']['Photos']}"
            )
