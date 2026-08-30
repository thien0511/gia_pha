import os
import tempfile
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone

from genealogy.constants import MAX_PEOPLE
from genealogy.models import Account, ClanSettings, Person
from genealogy.services.backup import create_backup_bytes, inspect_backup


class Command(BaseCommand):
    help = "Kiem tra ky thuat truoc khi phat hanh ung dung trong mang gia dinh."

    def handle(self, *args, **options):
        failures = []
        warnings = []

        def passed(message):
            self.stdout.write(f"[PASS] {message}")

        def failed(message):
            failures.append(message)
            self.stdout.write(f"[FAIL] {message}")

        def warned(message):
            warnings.append(message)
            self.stdout.write(f"[WARN] {message}")

        try:
            call_command("check", verbosity=0, stdout=self.stdout, stderr=self.stderr)
            passed("Django system check")
        except Exception as exc:
            failed(f"Django system check: {exc}")

        executor = MigrationExecutor(connection)
        pending = executor.migration_plan(executor.loader.graph.leaf_nodes())
        if pending:
            failed(f"Pending migrations: {len(pending)}")
        else:
            passed("Database migrations are current")

        database_path = Path(settings.DATABASES["default"]["NAME"])
        media_root = Path(settings.MEDIA_ROOT)
        for label, directory in (("database", database_path.parent), ("media", media_root)):
            try:
                directory.mkdir(parents=True, exist_ok=True)
                with tempfile.NamedTemporaryFile(dir=directory, prefix="gia-pha-check-", delete=True):
                    pass
                passed(f"Writable {label} directory: {directory}")
            except OSError as exc:
                failed(f"Cannot write {label} directory {directory}: {exc}")

        people_count = Person.objects.filter(deleted_at__isnull=True).count()
        account_count = Account.objects.count()
        photo_count = Person.objects.exclude(photo="").count()
        if people_count <= MAX_PEOPLE and account_count <= 10 and photo_count <= 200:
            passed(f"Capacity people={people_count}, accounts={account_count}, photos={photo_count}")
        else:
            failed(f"Capacity exceeded people={people_count}, accounts={account_count}, photos={photo_count}")

        if Account.objects.filter(role=Account.Role.ADMIN, is_active=True).exists():
            passed("At least one active family administrator")
        else:
            failed("No active family administrator")

        clan = ClanSettings.load()
        if clan.root_person and clan.root_person.deleted_at is None and clan.root_person.is_clan_member:
            passed("Root person is configured and active")
        else:
            failed("Root person is missing, deleted, or outside the clan")

        vendor_root = settings.BASE_DIR / "static" / "vendor" / "family-chart"
        vendor_files = {
            "family-chart.min.js": 100_000,
            "family-chart.css": 10_000,
            "d3.min.js": 250_000,
            "LICENSE-family-chart.txt": 500,
            "LICENSE-d3.txt": 500,
        }
        missing_vendor = [
            name for name, minimum in vendor_files.items()
            if not (vendor_root / name).exists() or (vendor_root / name).stat().st_size < minimum
        ]
        if missing_vendor:
            failed("Missing or truncated local static assets: " + ", ".join(missing_vendor))
        else:
            passed("family-chart and D3 are packaged locally")

        try:
            preview = inspect_backup(create_backup_bytes())
            passed(
                "Backup export validation "
                f"people={preview['counts']['People']}, photos={preview['counts']['Photos']}"
            )
        except Exception as exc:
            failed(f"Backup export validation: {exc}")

        if clan.last_backup_at and clan.last_backup_at >= timezone.now() - timedelta(days=7):
            passed("External backup timestamp is within seven days")
        else:
            warned("No recent exported backup; download ZIP and copy it to USB or another disk")

        if settings.ALLOWED_HOSTS == ["*"]:
            warned("DJANGO_ALLOWED_HOSTS is '*'; acceptable only for the private LAN MVP")
        if settings.SECRET_KEY == "local-development-only-change-before-internet":
            warned("Default local secret is in use; replace before publishing to the Internet")
        if settings.DEBUG:
            warned("DJANGO_DEBUG=1; acceptable for local LAN only")

        self.stdout.write(f"Summary: {len(failures)} failure(s), {len(warnings)} warning(s)")
        if failures:
            raise CommandError("Release check failed. Fix all [FAIL] items before use.")
