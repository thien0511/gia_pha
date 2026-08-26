from getpass import getpass

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from genealogy.managers import normalize_vietnamese_phone
from genealogy.models import Account, ClanSettings


class Command(BaseCommand):
    help = "Thiết lập dòng họ và tài khoản quản trị đầu tiên theo cách tương tác."

    @transaction.atomic
    def handle(self, *args, **options):
        if Account.objects.exists():
            raise CommandError("Ứng dụng đã có tài khoản. Hãy quản lý tài khoản trong giao diện web.")
        clan_name = input("Tên gia phả (ví dụ: Gia phả họ Nguyễn): ").strip() or "Gia phả dòng họ"
        display_name = input("Tên hiển thị của quản trị viên: ").strip() or "Quản trị viên"
        raw_phone = input("Số điện thoại quản trị viên: ").strip()
        try:
            phone = normalize_vietnamese_phone(raw_phone)
        except ValueError as exc:
            raise CommandError(str(exc)) from exc
        pin = getpass("PIN 6 số: ")
        confirm = getpass("Nhập lại PIN 6 số: ")
        if len(pin) != 6 or not pin.isdigit():
            raise CommandError("PIN phải gồm đúng sáu chữ số.")
        if pin != confirm:
            raise CommandError("Hai lần nhập PIN chưa giống nhau.")

        Account.objects.create_user(
            phone_number=phone,
            password=pin,
            first_name=display_name,
            role=Account.Role.ADMIN,
            is_staff=True,
        )
        settings = ClanSettings.load()
        settings.clan_name = clan_name
        settings.save(update_fields=["clan_name"])
        self.stdout.write(self.style.SUCCESS("Initial family administrator is ready."))
