from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Q

from .managers import normalize_vietnamese_phone
from .models import Account, Person


class LoginForm(forms.Form):
    phone_number = forms.CharField(label="Số điện thoại", max_length=20)
    pin = forms.CharField(
        label="Mã PIN 6 số",
        min_length=6,
        max_length=6,
        widget=forms.PasswordInput(attrs={"inputmode": "numeric", "autocomplete": "current-password"}),
    )

    def clean_phone_number(self):
        try:
            return normalize_vietnamese_phone(self.cleaned_data["phone_number"])
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc

    def clean_pin(self):
        value = self.cleaned_data["pin"]
        if not value.isdigit():
            raise ValidationError("PIN phải gồm đúng sáu chữ số.")
        return value


class AddChildForm(forms.Form):
    full_name = forms.CharField(label="Họ và tên", max_length=150)
    familiar_name = forms.CharField(label="Tên thường gọi", max_length=100, required=False)
    birth_year = forms.IntegerField(label="Năm sinh", min_value=1800, max_value=2200, required=False)
    gender = forms.ChoiceField(label="Giới tính", choices=Person.Gender.choices)
    father = forms.ModelChoiceField(label="Cha", queryset=Person.objects.none(), required=False)
    mother = forms.ModelChoiceField(label="Mẹ", queryset=Person.objects.none(), required=False)

    @staticmethod
    def _wives_of(father):
        return Person.objects.filter(
            deleted_at__isnull=True,
            gender=Person.Gender.FEMALE,
        ).filter(
            Q(marriages_as_one__spouse_two=father)
            | Q(marriages_as_two__spouse_one=father)
        ).distinct().order_by("full_name")

    def __init__(self, *args, **kwargs):
        focus_person = kwargs.pop("focus_person", None)
        super().__init__(*args, **kwargs)
        active = Person.objects.filter(deleted_at__isnull=True).order_by("full_name")
        self.fields["father"].queryset = active.filter(gender=Person.Gender.MALE)
        self.fields["mother"].queryset = active.filter(gender=Person.Gender.FEMALE)

        selected_father = None
        if self.is_bound:
            father_id = self.data.get(self.add_prefix("father"))
            if father_id:
                try:
                    selected_father = self.fields["father"].queryset.filter(pk=father_id).first()
                except (ValidationError, ValueError):
                    selected_father = None
        elif focus_person and focus_person.gender == Person.Gender.MALE:
            selected_father = focus_person

        if selected_father:
            self.fields["mother"].queryset = self._wives_of(selected_father)

        if focus_person:
            if focus_person.gender == Person.Gender.FEMALE:
                self.fields["mother"].initial = focus_person
            elif focus_person.gender == Person.Gender.MALE:
                self.fields["father"].initial = focus_person

    def clean(self):
        cleaned = super().clean()
        if Person.objects.filter(deleted_at__isnull=True).count() >= 200:
            raise ValidationError("Cây đã đạt giới hạn 200 người của MVP.")
        if not cleaned.get("father") and not cleaned.get("mother"):
            raise ValidationError("Cần chọn ít nhất cha hoặc mẹ.")
        return cleaned


class PersonForm(forms.ModelForm):
    class Meta:
        model = Person
        fields = [
            "full_name", "familiar_name", "gender", "photo",
            "birth_day", "birth_month", "birth_year",
            "death_day", "death_month", "death_year",
            "hometown", "residence", "biography", "is_clan_member",
            "memorial_day", "memorial_month", "memorial_calendar",
            "memorial_is_leap_month",
        ]
        widgets = {
            "biography": forms.Textarea(attrs={"rows": 4}),
            "birth_day": forms.NumberInput(attrs={"min": 1, "max": 31}),
            "birth_month": forms.NumberInput(attrs={"min": 1, "max": 12}),
            "death_day": forms.NumberInput(attrs={"min": 1, "max": 31}),
            "death_month": forms.NumberInput(attrs={"min": 1, "max": 12}),
            "memorial_day": forms.NumberInput(attrs={"min": 1, "max": 30}),
            "memorial_month": forms.NumberInput(attrs={"min": 1, "max": 12}),
        }

    def clean_photo(self):
        photo = self.cleaned_data.get("photo")
        if photo and getattr(photo, "size", 0) > 5 * 1024 * 1024:
            raise ValidationError("Ảnh đại diện không được lớn hơn 5 MB.")
        return photo

    def clean(self):
        cleaned = super().clean()
        if self.instance._state.adding and Person.objects.filter(deleted_at__isnull=True).count() >= 200:
            raise ValidationError("Cây đã đạt giới hạn 200 người của MVP.")
        return cleaned


class BackupUploadForm(forms.Form):
    backup_file = forms.FileField(label="Chọn tệp backup ZIP")

    def clean_backup_file(self):
        uploaded = self.cleaned_data["backup_file"]
        if not uploaded.name.lower().endswith(".zip"):
            raise ValidationError("Hãy chọn đúng tệp ZIP đã xuất từ ứng dụng.")
        if uploaded.size > 250 * 1024 * 1024:
            raise ValidationError("Tệp backup không được lớn hơn 250 MB.")
        return uploaded


class AccountCreateForm(forms.Form):
    phone_number = forms.CharField(label="Số điện thoại", max_length=20)
    first_name = forms.CharField(label="Tên hiển thị", max_length=80)
    role = forms.ChoiceField(label="Vai trò", choices=Account.Role.choices)
    linked_person = forms.ModelChoiceField(
        label="Liên kết với hồ sơ", queryset=Person.objects.none(), required=False
    )
    pin = forms.CharField(
        label="PIN 6 số", min_length=6, max_length=6,
        widget=forms.PasswordInput(attrs={"inputmode": "numeric", "autocomplete": "new-password"}),
    )
    pin_confirm = forms.CharField(
        label="Nhập lại PIN", min_length=6, max_length=6,
        widget=forms.PasswordInput(attrs={"inputmode": "numeric", "autocomplete": "new-password"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["linked_person"].queryset = Person.objects.filter(
            deleted_at__isnull=True, account__isnull=True
        ).order_by("full_name")

    def clean_phone_number(self):
        try:
            phone = normalize_vietnamese_phone(self.cleaned_data["phone_number"])
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        if Account.objects.filter(phone_number=phone).exists():
            raise ValidationError("Số điện thoại này đã có tài khoản.")
        return phone

    def clean(self):
        cleaned = super().clean()
        pin = cleaned.get("pin") or ""
        if pin and not pin.isdigit():
            self.add_error("pin", "PIN phải gồm đúng sáu chữ số.")
        if pin and cleaned.get("pin_confirm") != pin:
            self.add_error("pin_confirm", "Hai lần nhập PIN chưa giống nhau.")
        return cleaned


class ResetPinForm(forms.Form):
    pin = forms.CharField(
        label="PIN mới 6 số", min_length=6, max_length=6,
        widget=forms.PasswordInput(attrs={"inputmode": "numeric", "autocomplete": "new-password"}),
    )
    pin_confirm = forms.CharField(
        label="Nhập lại PIN mới", min_length=6, max_length=6,
        widget=forms.PasswordInput(attrs={"inputmode": "numeric", "autocomplete": "new-password"}),
    )

    def clean(self):
        cleaned = super().clean()
        pin = cleaned.get("pin") or ""
        if pin and not pin.isdigit():
            self.add_error("pin", "PIN phải gồm đúng sáu chữ số.")
        if pin and cleaned.get("pin_confirm") != pin:
            self.add_error("pin_confirm", "Hai lần nhập PIN chưa giống nhau.")
        return cleaned


class AddRelativeForm(forms.Form):
    class RelationType:
        PARENT = "parent"
        SPOUSE = "spouse"
        SIBLING = "sibling"
        choices = (
            (PARENT, "Cha hoặc mẹ"),
            (SPOUSE, "Vợ hoặc chồng"),
            (SIBLING, "Anh, chị hoặc em"),
        )

    relation_type = forms.ChoiceField(label="Quan hệ", choices=RelationType.choices)
    full_name = forms.CharField(label="Họ và tên", max_length=150)
    familiar_name = forms.CharField(label="Tên thường gọi", max_length=100, required=False)
    birth_year = forms.IntegerField(label="Năm sinh", min_value=1800, max_value=2200, required=False)
    gender = forms.ChoiceField(label="Giới tính", choices=Person.Gender.choices)
    confirm_duplicate = forms.BooleanField(
        label="Tôi đã kiểm tra và đây là người khác", required=False
    )

    def __init__(self, *args, **kwargs):
        self.focus_person = kwargs.pop("focus_person")
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        if Person.objects.filter(deleted_at__isnull=True).count() >= 200:
            raise ValidationError("Cây đã đạt giới hạn 200 người của MVP.")
        name = cleaned.get("full_name")
        year = cleaned.get("birth_year")
        if name:
            possible = Person.objects.filter(deleted_at__isnull=True, full_name__iexact=name)
            if year:
                possible = possible.filter(birth_year=year)
            if possible.exists() and not cleaned.get("confirm_duplicate"):
                self.add_error(
                    "confirm_duplicate",
                    "Đã có người trùng tên hoặc năm sinh. Hãy mở tìm kiếm để kiểm tra, rồi xác nhận nếu đây là người khác.",
                )
        relation = cleaned.get("relation_type")
        if relation == self.RelationType.PARENT and self.focus_person.parent_links.count() >= 2:
            self.add_error("relation_type", "Hồ sơ này đã có đủ hai cha/mẹ. Hãy kiểm tra lại quan hệ hiện có.")
        if relation == self.RelationType.SIBLING and not self.focus_person.parent_links.exists():
            self.add_error("relation_type", "Cần khai báo ít nhất một cha hoặc mẹ trước khi thêm anh/chị/em.")
        return cleaned
