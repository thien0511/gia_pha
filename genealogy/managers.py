import re

from django.contrib.auth.base_user import BaseUserManager


def normalize_vietnamese_phone(value: str) -> str:
    digits = re.sub(r"\D", "", value or "")
    if digits.startswith("84") and len(digits) == 11:
        return "+" + digits
    if digits.startswith("0") and len(digits) == 10:
        return "+84" + digits[1:]
    if len(digits) == 9:
        return "+84" + digits
    raise ValueError("Số điện thoại Việt Nam chưa đúng định dạng.")


class AccountManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, phone_number, password, **extra_fields):
        if not phone_number:
            raise ValueError("Cần có số điện thoại.")
        normalized = normalize_vietnamese_phone(phone_number)
        user = self.model(phone_number=normalized, **extra_fields)
        user.set_password(password)
        user.full_clean(exclude=["password"])
        user.save(using=self._db)
        return user

    def create_user(self, phone_number, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(phone_number, password, **extra_fields)

    def create_superuser(self, phone_number, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", "admin")
        if extra_fields.get("is_staff") is not True or extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser phải có is_staff=True và is_superuser=True.")
        return self._create_user(phone_number, password, **extra_fields)
