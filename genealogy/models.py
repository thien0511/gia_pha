import calendar
import uuid
from datetime import timedelta

from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from .managers import AccountManager, normalize_vietnamese_phone


def person_photo_path(instance, filename):
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else "jpg"
    return f"people/{instance.pk}.{extension}"


class Account(AbstractUser):
    class Role(models.TextChoices):
        VIEWER = "viewer", "Thành viên"
        ADMIN = "admin", "Quản trị viên"

    username = None
    phone_number = models.CharField("Số điện thoại", max_length=16, unique=True)
    role = models.CharField("Vai trò", max_length=10, choices=Role.choices, default=Role.VIEWER)
    linked_person = models.OneToOneField(
        "Person", null=True, blank=True, on_delete=models.SET_NULL, related_name="account"
    )
    failed_login_attempts = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    USERNAME_FIELD = "phone_number"
    REQUIRED_FIELDS = []
    objects = AccountManager()

    class Meta:
        verbose_name = "Tài khoản"
        verbose_name_plural = "Tài khoản"

    def clean(self):
        super().clean()
        try:
            self.phone_number = normalize_vietnamese_phone(self.phone_number)
        except ValueError as exc:
            raise ValidationError({"phone_number": str(exc)}) from exc

    @property
    def is_family_admin(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def is_temporarily_locked(self):
        return bool(self.locked_until and self.locked_until > timezone.now())

    def register_failed_login(self):
        self.failed_login_attempts += 1
        if self.failed_login_attempts >= 3:
            self.locked_until = timezone.now() + timedelta(minutes=15)
            self.failed_login_attempts = 0
        self.save(update_fields=["failed_login_attempts", "locked_until"])

    def clear_login_failures(self):
        if self.failed_login_attempts or self.locked_until:
            self.failed_login_attempts = 0
            self.locked_until = None
            self.save(update_fields=["failed_login_attempts", "locked_until"])

    def __str__(self):
        return self.get_full_name() or self.phone_number


class Person(models.Model):
    class Gender(models.TextChoices):
        MALE = "male", "Nam"
        FEMALE = "female", "Nữ"
        OTHER = "other", "Khác"
        UNKNOWN = "unknown", "Chưa rõ"

    class CalendarType(models.TextChoices):
        SOLAR = "solar", "Dương lịch"
        LUNAR = "lunar", "Âm lịch"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    full_name = models.CharField("Họ và tên", max_length=150)
    familiar_name = models.CharField("Tên thường gọi", max_length=100, blank=True)
    gender = models.CharField("Giới tính", max_length=10, choices=Gender.choices, default=Gender.UNKNOWN)
    photo = models.ImageField("Ảnh đại diện", upload_to=person_photo_path, blank=True)

    birth_day = models.PositiveSmallIntegerField(null=True, blank=True)
    birth_month = models.PositiveSmallIntegerField(null=True, blank=True)
    birth_year = models.PositiveSmallIntegerField(null=True, blank=True)
    death_day = models.PositiveSmallIntegerField(null=True, blank=True)
    death_month = models.PositiveSmallIntegerField(null=True, blank=True)
    death_year = models.PositiveSmallIntegerField(null=True, blank=True)

    memorial_day = models.PositiveSmallIntegerField("Ngày giỗ", null=True, blank=True)
    memorial_month = models.PositiveSmallIntegerField("Tháng giỗ", null=True, blank=True)
    memorial_calendar = models.CharField(
        "Loại lịch", max_length=8, choices=CalendarType.choices, default=CalendarType.LUNAR
    )
    memorial_is_leap_month = models.BooleanField("Tháng nhuận", default=False)

    hometown = models.CharField("Quê quán", max_length=200, blank=True)
    residence = models.CharField("Nơi ở", max_length=200, blank=True)
    biography = models.TextField("Tiểu sử", blank=True)
    is_clan_member = models.BooleanField("Thuộc dòng họ", default=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["full_name", "birth_year"]
        verbose_name = "Thành viên"
        verbose_name_plural = "Thành viên"
        indexes = [models.Index(fields=["full_name"]), models.Index(fields=["deleted_at"])]

    def clean(self):
        errors = {}
        for prefix in ("birth", "death"):
            day = getattr(self, f"{prefix}_day")
            month = getattr(self, f"{prefix}_month")
            year = getattr(self, f"{prefix}_year")
            if day and not month:
                errors[f"{prefix}_month"] = "Cần nhập tháng khi đã có ngày."
            if month and not 1 <= month <= 12:
                errors[f"{prefix}_month"] = "Tháng phải từ 1 đến 12."
            if day and not 1 <= day <= 31:
                errors[f"{prefix}_day"] = "Ngày phải từ 1 đến 31."
            if day and month and year:
                try:
                    max_day = calendar.monthrange(year, month)[1]
                    if day > max_day:
                        errors[f"{prefix}_day"] = "Ngày không tồn tại trong tháng đã chọn."
                except (ValueError, OverflowError):
                    errors[f"{prefix}_year"] = "Năm chưa hợp lệ."
        if bool(self.memorial_day) != bool(self.memorial_month):
            errors["memorial_day"] = "Ngày và tháng giỗ phải được nhập cùng nhau."
        if self.memorial_day and not 1 <= self.memorial_day <= 30:
            errors["memorial_day"] = "Ngày giỗ phải từ 1 đến 30."
        if self.memorial_month and not 1 <= self.memorial_month <= 12:
            errors["memorial_month"] = "Tháng giỗ phải từ 1 đến 12."
        if self.memorial_calendar == self.CalendarType.SOLAR and self.memorial_is_leap_month:
            errors["memorial_is_leap_month"] = "Chỉ âm lịch mới có tháng nhuận."
        if errors:
            raise ValidationError(errors)

    @property
    def is_deceased(self):
        return bool(self.death_year or self.memorial_day)

    @property
    def lifespan(self):
        if self.birth_year and self.death_year:
            return f"{self.birth_year}–{self.death_year}"
        if self.birth_year:
            return f"Sinh năm {self.birth_year}"
        if self.death_year:
            return f"Mất năm {self.death_year}"
        return "Chưa rõ năm sinh"

    @property
    def memorial_date_label(self):
        if not self.memorial_day or not self.memorial_month:
            return ""
        label = (
            f"Giỗ {self.memorial_day}/{self.memorial_month} "
            f"{self.get_memorial_calendar_display().lower()}"
        )
        if self.memorial_is_leap_month:
            label += " (tháng nhuận)"
        return label

    @property
    def initials(self):
        parts = [part for part in self.full_name.split() if part]
        if not parts:
            return "?"
        return "".join(part[0] for part in parts[-2:]).upper()

    @property
    def is_daughter(self):
        return self.is_clan_member and self.gender == self.Gender.FEMALE

    @property
    def is_son_in_law(self):
        return not self.is_clan_member and self.gender == self.Gender.MALE

    @property
    def can_add_children(self):
        return not (self.is_daughter or self.is_son_in_law)

    @property
    def can_be_root_person(self):
        return self.is_clan_member and not self.is_daughter

    def soft_delete(self):
        self.deleted_at = timezone.now()
        self.save(update_fields=["deleted_at", "updated_at"])

    def restore(self):
        self.deleted_at = None
        self.save(update_fields=["deleted_at", "updated_at"])

    def __str__(self):
        return self.full_name


class ParentChild(models.Model):
    class RelationshipType(models.TextChoices):
        BIOLOGICAL = "biological", "Con ruột"
        ADOPTIVE = "adoptive", "Con nuôi"

    parent = models.ForeignKey(Person, on_delete=models.CASCADE, related_name="child_links")
    child = models.ForeignKey(Person, on_delete=models.CASCADE, related_name="parent_links")
    relationship_type = models.CharField(
        "Loại quan hệ",
        max_length=10,
        choices=RelationshipType.choices,
        default=RelationshipType.BIOLOGICAL,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Quan hệ cha/mẹ-con"
        verbose_name_plural = "Quan hệ cha/mẹ-con"
        constraints = [
            models.UniqueConstraint(fields=["parent", "child"], name="unique_parent_child"),
            models.CheckConstraint(condition=~Q(parent=models.F("child")), name="parent_not_self"),
        ]

    @classmethod
    def validate_parent_slot(
        cls,
        *,
        child_id,
        parent_gender,
        relationship_type,
        exclude_pk=None,
    ):
        if parent_gender not in (Person.Gender.MALE, Person.Gender.FEMALE):
            return
        same_role_links = cls.objects.filter(
            child_id=child_id,
            parent__gender=parent_gender,
        ).exclude(pk=exclude_pk)
        role = "cha" if parent_gender == Person.Gender.MALE else "mẹ"
        role_types = list(same_role_links.values_list("relationship_type", flat=True))
        if relationship_type in role_types:
            relationship_label = (
                "ruột"
                if relationship_type == cls.RelationshipType.BIOLOGICAL
                else "nuôi"
            )
            raise ValidationError(
                {
                    "relationship_type": (
                        f"Một người chỉ có thể có một {role} {relationship_label}. "
                        f"Chỉ được có hai {role} khi một người là {role} ruột "
                        f"và người còn lại là {role} nuôi."
                    )
                }
            )
        if len(role_types) >= 2:
            raise ValidationError(
                f"Một người chỉ có thể có tối đa hai {role}: một {role} ruột và một {role} nuôi."
            )

    def clean(self):
        if not self.parent_id or not self.child_id:
            return
        if self.parent_id == self.child_id:
            raise ValidationError("Một người không thể là cha/mẹ của chính mình.")
        self.validate_parent_slot(
            child_id=self.child_id,
            parent_gender=self.parent.gender,
            relationship_type=self.relationship_type,
            exclude_pk=self.pk,
        )
        frontier = [self.child_id]
        visited = set()
        while frontier:
            current = frontier.pop()
            if current in visited:
                continue
            visited.add(current)
            descendants = list(
                ParentChild.objects.filter(parent_id=current)
                .exclude(pk=self.pk)
                .values_list("child_id", flat=True)
            )
            if self.parent_id in descendants:
                raise ValidationError("Quan hệ này sẽ tạo vòng lặp trong cây gia phả.")
            frontier.extend(descendants)

    def save(self, *args, **kwargs):
        self.full_clean()
        result = super().save(*args, **kwargs)
        if (
            self.parent.is_clan_member
            and self.parent.gender == Person.Gender.MALE
            and not self.child.is_clan_member
        ):
            self.child.is_clan_member = True
            self.child.save(update_fields=["is_clan_member", "updated_at"])
        return result

    def __str__(self):
        return f"{self.parent} → {self.child} ({self.get_relationship_type_display()})"


class Marriage(models.Model):
    spouse_one = models.ForeignKey(Person, on_delete=models.CASCADE, related_name="marriages_as_one")
    spouse_two = models.ForeignKey(Person, on_delete=models.CASCADE, related_name="marriages_as_two")
    start_year = models.PositiveSmallIntegerField(null=True, blank=True)
    end_year = models.PositiveSmallIntegerField(null=True, blank=True)
    wife_order = models.PositiveSmallIntegerField("Thứ bậc người vợ", default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Quan hệ vợ/chồng"
        verbose_name_plural = "Quan hệ vợ/chồng"
        constraints = [
            models.UniqueConstraint(fields=["spouse_one", "spouse_two"], name="unique_marriage_direction"),
            models.CheckConstraint(condition=~Q(spouse_one=models.F("spouse_two")), name="spouse_not_self"),
        ]

    def clean(self):
        if not self.spouse_one_id or not self.spouse_two_id:
            return
        if self.spouse_one_id == self.spouse_two_id:
            raise ValidationError("Một người không thể kết hôn với chính mình.")
        if {self.spouse_one.gender, self.spouse_two.gender} != {
            Person.Gender.MALE,
            Person.Gender.FEMALE,
        }:
            raise ValidationError(
                "Quan hệ vợ/chồng phải gồm một người nam và một người nữ."
            )
        if self.spouse_one.is_clan_member == self.spouse_two.is_clan_member:
            raise ValidationError(
                "Quan hệ vợ/chồng phải gồm đúng một người thuộc dòng họ "
                "và một người ngoài dòng họ."
            )
        reverse_exists = Marriage.objects.filter(
            spouse_one_id=self.spouse_two_id, spouse_two_id=self.spouse_one_id
        ).exclude(pk=self.pk).exists()
        if reverse_exists:
            raise ValidationError("Quan hệ vợ/chồng này đã tồn tại.")
        if self.wife_order < 1:
            raise ValidationError({"wife_order": "Thứ bậc người vợ phải từ 1 trở lên."})
        husband = self.husband
        if husband:
            existing_marriages = (
                Marriage.objects.filter(Q(spouse_one=husband) | Q(spouse_two=husband))
                .exclude(pk=self.pk)
                .select_related("spouse_one", "spouse_two")
            )
            if any(
                marriage.wife is not None and marriage.wife_order == self.wife_order
                for marriage in existing_marriages
            ):
                raise ValidationError(
                    {"wife_order": f"{husband.full_name} đã có vợ ở thứ bậc này."}
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def other_spouse(self, person):
        return self.spouse_two if self.spouse_one_id == person.pk else self.spouse_one

    @classmethod
    def next_wife_order(cls, husband):
        used_orders = {
            marriage.wife_order
            for marriage in cls.objects.filter(
                Q(spouse_one=husband) | Q(spouse_two=husband)
            ).select_related("spouse_one", "spouse_two")
            if marriage.wife is not None
        }
        wife_order = 1
        while wife_order in used_orders:
            wife_order += 1
        return wife_order

    @property
    def husband(self):
        if self.spouse_one.gender == Person.Gender.MALE and self.spouse_two.gender == Person.Gender.FEMALE:
            return self.spouse_one
        if self.spouse_two.gender == Person.Gender.MALE and self.spouse_one.gender == Person.Gender.FEMALE:
            return self.spouse_two
        return None

    @property
    def wife(self):
        husband = self.husband
        return self.other_spouse(husband) if husband else None

    @property
    def wife_order_label(self):
        return "Vợ cả" if self.wife_order == 1 else f"Vợ {self.wife_order}"

    def __str__(self):
        return f"{self.spouse_one} — {self.spouse_two}"


class ClanSettings(models.Model):
    root_person = models.ForeignKey(
        Person, null=True, blank=True, on_delete=models.SET_NULL, related_name="root_for_settings"
    )
    clan_name = models.CharField(max_length=150, default="Gia phả dòng họ")
    last_backup_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Thiết lập dòng họ"
        verbose_name_plural = "Thiết lập dòng họ"

    def save(self, *args, **kwargs):
        self.pk = 1
        return super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return self.clan_name
