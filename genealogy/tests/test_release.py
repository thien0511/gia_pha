from io import StringIO

from django.core.management import call_command
from django.test import TestCase, override_settings

from genealogy.models import Account, ClanSettings, Person


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ReleaseCheckTests(TestCase):
    def setUp(self):
        root = Person.objects.create(full_name="Thủy tổ kiểm thử")
        clan = ClanSettings.load()
        clan.root_person = root
        clan.save(update_fields=["root_person"])
        Account.objects.create_user(
            phone_number="0987000000",
            password="654321",
            role=Account.Role.ADMIN,
        )

    def test_release_check_passes_for_a_configured_local_installation(self):
        output = StringIO()

        call_command("release_check", stdout=output)

        report = output.getvalue()
        self.assertIn("[PASS] Database migrations are current", report)
        self.assertIn("[PASS] Root person is configured and active", report)
        self.assertIn("Summary: 0 failure(s)", report)
