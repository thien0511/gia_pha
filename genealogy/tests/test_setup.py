from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase, override_settings

from genealogy.models import Account, ClanSettings


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class SetupCommandTests(TestCase):
    @patch("genealogy.management.commands.setup_family.getpass", side_effect=["654321", "654321"])
    @patch(
        "builtins.input",
        side_effect=["Gia phả họ Trần", "Quản trị gia đình", "0987 111 222"],
    )
    def test_first_setup_creates_admin_without_echoing_pin(self, _input, _getpass):
        output = StringIO()
        call_command("setup_family", stdout=output)
        account = Account.objects.get(phone_number="+84987111222")
        self.assertTrue(account.is_family_admin)
        self.assertTrue(account.is_staff)
        self.assertTrue(account.check_password("654321"))
        self.assertEqual(ClanSettings.load().clan_name, "Gia phả họ Trần")
        self.assertNotIn("654321", output.getvalue())
