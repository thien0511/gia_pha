from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Q

from .constants import MAX_PEOPLE
from .managers import normalize_vietnamese_phone
from .models import Account, Marriage, ParentChild, Person


def _parent_child_candidate_is_valid(
    parent,
    child,
    relationship_type,
    *,
    exclude_pk=None,
    require_parent_context=False,
):
    if parent.pk == child.pk or not parent.can_add_children:
        return False
    if (
        ParentChild.objects.filter(parent=parent, child=child)
        .exclude(pk=exclude_pk)
        .exists()
    ):
        return False
    if Marriage.objects.filter(
        Q(spouse_one=parent, spouse_two=child)
        | Q(spouse_one=child, spouse_two=parent)
    ).exists():
        return False
    if require_parent_context:
        existing_links = list(
            child.parent_links.select_related("parent").exclude(pk=exclude_pk)
        )
        known_genders = {
            link.parent.gender
            for link in existing_links
            if link.parent.gender in (Person.Gender.MALE, Person.Gender.FEMALE)
        }
        if known_genders == {Person.Gender.MALE} and parent.gender != Person.Gender.FEMALE:
            return False
        if known_genders == {Person.Gender.FEMALE} and parent.gender != Person.Gender.MALE:
            return False
        if relationship_type == ParentChild.RelationshipType.BIOLOGICAL:
            opposite_gender = (
                Person.Gender.FEMALE
                if parent.gender == Person.Gender.MALE
                else Person.Gender.MALE
                if parent.gender == Person.Gender.FEMALE
                else None
            )
            existing_biological_parent = next(
                (
                    link.parent
                    for link in existing_links
                    if link.relationship_type == ParentChild.RelationshipType.BIOLOGICAL
                    and link.parent.gender == opposite_gender
                ),
                None,
            )
            if existing_biological_parent and not Marriage.objects.filter(
                Q(spouse_one=parent, spouse_two=existing_biological_parent)
                | Q(spouse_one=existing_biological_parent, spouse_two=parent)
            ).exists():
                return False
    candidate = ParentChild(
        parent=parent,
        child=child,
        relationship_type=relationship_type,
    )
    candidate.pk = exclude_pk
    try:
        candidate.clean()
    except ValidationError:
        return False
    return True


def _marriage_candidate_is_valid(first, second, *, exclude_pk=None):
    if first.pk == second.pk or first.is_clan_member == second.is_clan_member:
        return False
    if {first.gender, second.gender} != {
        Person.Gender.MALE,
        Person.Gender.FEMALE,
    }:
        return False
    if (
        Marriage.objects.filter(
            Q(spouse_one=first, spouse_two=second)
            | Q(spouse_one=second, spouse_two=first)
        )
        .exclude(pk=exclude_pk)
        .exists()
    ):
        return False
    if ParentChild.objects.filter(
        Q(parent=first, child=second) | Q(parent=second, child=first)
    ).exists():
        return False
    return True


def _selected_value(form, field_name, fallback=None):
    if form.is_bound:
        return form.data.get(form.add_prefix(field_name)) or fallback
    return form.initial.get(field_name) or fallback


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
    relationship_type = forms.ChoiceField(
        label="Loại quan hệ cha/mẹ–con",
        choices=ParentChild.RelationshipType.choices,
        initial=ParentChild.RelationshipType.BIOLOGICAL,
        required=False,
        help_text="Áp dụng cho cả cha và mẹ được chọn.",
    )

    @staticmethod
    def _husbands_of(mother):
        return Person.objects.filter(
            deleted_at__isnull=True,
            gender=Person.Gender.MALE,
            is_clan_member=True,
        ).filter(
            Q(marriages_as_one__spouse_two=mother)
            | Q(marriages_as_two__spouse_one=mother)
        ).distinct().order_by("full_name")

    @staticmethod
    def _wives_of(father):
        return Person.objects.filter(
            deleted_at__isnull=True,
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        ).filter(
            Q(marriages_as_one__spouse_two=father)
            | Q(marriages_as_two__spouse_one=father)
        ).distinct().order_by("full_name")

    def __init__(self, *args, **kwargs):
        focus_person = kwargs.pop("focus_person", None)
        super().__init__(*args, **kwargs)
        active = Person.objects.filter(deleted_at__isnull=True).order_by("full_name")
        self.fields["father"].queryset = active.filter(
            gender=Person.Gender.MALE,
            is_clan_member=True,
        )
        self.fields["mother"].queryset = active.filter(
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )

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
                self.fields["father"].queryset = self._husbands_of(focus_person)
                self.fields["mother"].initial = focus_person
            elif focus_person.gender == Person.Gender.MALE:
                self.fields["father"].initial = focus_person

    def clean(self):
        cleaned = super().clean()
        if Person.objects.filter(deleted_at__isnull=True).count() >= MAX_PEOPLE:
            raise ValidationError(f"Cây đã đạt giới hạn {MAX_PEOPLE} người của MVP.")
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
        if self.instance._state.adding and Person.objects.filter(deleted_at__isnull=True).count() >= MAX_PEOPLE:
            raise ValidationError(f"Cây đã đạt giới hạn {MAX_PEOPLE} người của MVP.")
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


class ExcelImportUploadForm(forms.Form):
    excel_file = forms.FileField(label="Chọn file Excel đã nhập")

    def clean_excel_file(self):
        uploaded = self.cleaned_data["excel_file"]
        if not uploaded.name.lower().endswith(".xlsx"):
            raise ValidationError("Hãy chọn file .xlsx được tạo từ mẫu của ứng dụng.")
        if uploaded.size > 10 * 1024 * 1024:
            raise ValidationError("File Excel không được lớn hơn 10 MB.")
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
        choices = (
            (PARENT, "Cha hoặc mẹ"),
            (SPOUSE, "Vợ hoặc chồng"),
        )

    relation_type = forms.ChoiceField(label="Quan hệ", choices=RelationType.choices)
    full_name = forms.CharField(label="Họ và tên", max_length=150)
    familiar_name = forms.CharField(label="Tên thường gọi", max_length=100, required=False)
    birth_year = forms.IntegerField(label="Năm sinh", min_value=1800, max_value=2200, required=False)
    gender = forms.ChoiceField(label="Giới tính", choices=Person.Gender.choices)
    wife_order = forms.IntegerField(
        label="Nếu là vợ: đây là vợ thứ mấy?",
        min_value=1,
        initial=1,
        required=False,
        help_text="Chỉ áp dụng khi thêm vợ: nhập 1 cho Vợ cả, 2 cho Vợ 2, ...",
    )
    parent_child_type = forms.ChoiceField(
        label="Nếu là cha/mẹ: loại quan hệ",
        choices=ParentChild.RelationshipType.choices,
        initial=ParentChild.RelationshipType.BIOLOGICAL,
        required=False,
        help_text="Chọn Con nuôi khi người đang mở là con nuôi của cha/mẹ này.",
    )
    confirm_duplicate = forms.BooleanField(
        label="Tôi đã kiểm tra và đây là người khác", required=False
    )

    def __init__(self, *args, **kwargs):
        self.focus_person = kwargs.pop("focus_person")
        super().__init__(*args, **kwargs)
        if self.focus_person.gender == Person.Gender.MALE:
            self.fields["wife_order"].initial = Marriage.next_wife_order(self.focus_person)

    def clean(self):
        cleaned = super().clean()
        if Person.objects.filter(deleted_at__isnull=True).count() >= MAX_PEOPLE:
            raise ValidationError(f"Cây đã đạt giới hạn {MAX_PEOPLE} người của MVP.")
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
        gender = cleaned.get("gender")
        has_valid_spouse_genders = {
            self.focus_person.gender,
            gender,
        } == {Person.Gender.MALE, Person.Gender.FEMALE}
        if relation == self.RelationType.SPOUSE and not has_valid_spouse_genders:
            self.add_error(
                "gender",
                "Quan hệ vợ/chồng phải gồm một người nam và một người nữ.",
            )
        if relation == self.RelationType.SPOUSE and has_valid_spouse_genders:
            wife_order = cleaned.get("wife_order")
            if not wife_order:
                husband = (
                    self.focus_person
                    if self.focus_person.gender == Person.Gender.MALE
                    else None
                )
                cleaned["wife_order"] = (
                    Marriage.next_wife_order(husband) if husband else 1
                )
            else:
                husband = self.focus_person if self.focus_person.gender == Person.Gender.MALE else None
                if husband:
                    marriages = Marriage.objects.filter(
                        Q(spouse_one=husband) | Q(spouse_two=husband),
                        wife_order=wife_order,
                    ).select_related("spouse_one", "spouse_two")
                    if any(marriage.wife is not None for marriage in marriages):
                        self.add_error(
                            "wife_order",
                            f"{husband.full_name} đã có vợ ở thứ bậc này.",
                        )
        if relation == self.RelationType.PARENT and gender:
            try:
                ParentChild.validate_parent_slot(
                    child_id=self.focus_person.pk,
                    parent_gender=gender,
                    relationship_type=(
                        cleaned.get("parent_child_type")
                        or ParentChild.RelationshipType.BIOLOGICAL
                    ),
                )
            except ValidationError as exc:
                for message in exc.messages:
                    self.add_error("parent_child_type", message)
        return cleaned


class ExistingPersonChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, person):
        return f"{person.full_name} — {person.lifespan}"


class ParentChildRelationshipForm(forms.ModelForm):
    parent = ExistingPersonChoiceField(
        label="Cha hoặc mẹ",
        queryset=Person.objects.none(),
        empty_label=None,
    )
    child = ExistingPersonChoiceField(
        label="Người con",
        queryset=Person.objects.none(),
        empty_label=None,
    )

    class Meta:
        model = ParentChild
        fields = ("parent", "child", "relationship_type")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        active_people = Person.objects.filter(deleted_at__isnull=True).order_by(
            "full_name", "birth_year"
        )
        selected_type = _selected_value(
            self,
            "relationship_type",
            self.instance.relationship_type
            if self.instance.pk
            else ParentChild.RelationshipType.BIOLOGICAL,
        )
        selected_parent = _selected_value(
            self,
            "parent",
            self.instance.parent_id if self.instance.pk else None,
        )
        selected_child = _selected_value(
            self,
            "child",
            self.instance.child_id if self.instance.pk else None,
        )
        selected_parent_id = getattr(selected_parent, "pk", selected_parent)
        selected_child_id = getattr(selected_child, "pk", selected_child)
        parent = active_people.filter(pk=selected_parent_id).first()
        child = active_people.filter(pk=selected_child_id).first()

        valid_parent_ids = []
        if child:
            valid_parent_ids = [
                candidate.pk
                for candidate in active_people
                if _parent_child_candidate_is_valid(
                    candidate,
                    child,
                    selected_type,
                    exclude_pk=self.instance.pk,
                    require_parent_context=True,
                )
            ]
        if self.instance.pk:
            valid_parent_ids.append(self.instance.parent_id)

        valid_child_ids = []
        if parent:
            valid_child_ids = [
                candidate.pk
                for candidate in active_people
                if _parent_child_candidate_is_valid(
                    parent,
                    candidate,
                    selected_type,
                    exclude_pk=self.instance.pk,
                    require_parent_context=True,
                )
            ]
        if self.instance.pk:
            valid_child_ids.append(self.instance.child_id)

        self.fields["parent"].queryset = active_people.filter(pk__in=valid_parent_ids)
        self.fields["child"].queryset = active_people.filter(pk__in=valid_child_ids)
        self.fields["relationship_type"].help_text = (
            "Mỗi người có tối đa một cha/mẹ ruột và một cha/mẹ nuôi cho từng giới tính."
        )

    def clean(self):
        cleaned = super().clean()
        parent = cleaned.get("parent")
        child = cleaned.get("child")
        if not parent or not child or parent.pk == child.pk:
            return cleaned

        parent_changed = not self.instance.pk or parent.pk != self.instance.parent_id
        if parent_changed and not parent.can_add_children:
            self.add_error(
                "parent",
                f"Trước mắt không thể thêm con cho {parent.full_name}.",
            )

        conflicting_marriage = Marriage.objects.filter(
            Q(spouse_one=parent, spouse_two=child)
            | Q(spouse_one=child, spouse_two=parent)
        ).exists()
        if conflicting_marriage:
            self.add_error(
                None,
                "Hai người này đang có quan hệ vợ/chồng. Hãy gỡ hoặc thay loại quan hệ cũ trước.",
            )
        return cleaned


class MarriageRelationshipForm(forms.ModelForm):
    spouse_one = ExistingPersonChoiceField(
        label="Người thứ nhất",
        queryset=Person.objects.none(),
        empty_label=None,
    )
    spouse_two = ExistingPersonChoiceField(
        label="Người thứ hai",
        queryset=Person.objects.none(),
        empty_label=None,
    )
    start_year = forms.IntegerField(
        label="Năm bắt đầu",
        min_value=1800,
        max_value=2200,
        required=False,
    )
    end_year = forms.IntegerField(
        label="Năm kết thúc",
        min_value=1800,
        max_value=2200,
        required=False,
    )
    wife_order = forms.IntegerField(
        label="Thứ bậc người vợ",
        min_value=1,
        help_text="Nhập 1 cho Vợ cả, 2 cho Vợ 2, 3 cho Vợ 3, ...",
    )

    class Meta:
        model = Marriage
        fields = ("spouse_one", "spouse_two", "start_year", "end_year", "wife_order")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        active_people = Person.objects.filter(deleted_at__isnull=True).order_by(
            "full_name", "birth_year"
        )
        selected_one = _selected_value(
            self,
            "spouse_one",
            self.instance.spouse_one_id if self.instance.pk else None,
        )
        selected_two = _selected_value(
            self,
            "spouse_two",
            self.instance.spouse_two_id if self.instance.pk else None,
        )
        selected_one_id = getattr(selected_one, "pk", selected_one)
        selected_two_id = getattr(selected_two, "pk", selected_two)
        spouse_one = active_people.filter(pk=selected_one_id).first()
        spouse_two = active_people.filter(pk=selected_two_id).first()

        valid_one_ids = []
        if spouse_two:
            valid_one_ids = [
                candidate.pk
                for candidate in active_people
                if _marriage_candidate_is_valid(
                    candidate,
                    spouse_two,
                    exclude_pk=self.instance.pk,
                )
            ]
        if self.instance.pk:
            valid_one_ids.append(self.instance.spouse_one_id)

        valid_two_ids = []
        if spouse_one:
            valid_two_ids = [
                candidate.pk
                for candidate in active_people
                if _marriage_candidate_is_valid(
                    spouse_one,
                    candidate,
                    exclude_pk=self.instance.pk,
                )
            ]
        if self.instance.pk:
            valid_two_ids.append(self.instance.spouse_two_id)

        self.fields["spouse_one"].queryset = active_people.filter(pk__in=valid_one_ids)
        self.fields["spouse_two"].queryset = active_people.filter(pk__in=valid_two_ids)

    def clean(self):
        cleaned = super().clean()
        spouse_one = cleaned.get("spouse_one")
        spouse_two = cleaned.get("spouse_two")
        start_year = cleaned.get("start_year")
        end_year = cleaned.get("end_year")

        if start_year and end_year and end_year < start_year:
            self.add_error(
                "end_year",
                "Năm kết thúc không được nhỏ hơn năm bắt đầu.",
            )

        if not spouse_one or not spouse_two or spouse_one.pk == spouse_two.pk:
            return cleaned
        conflicting_parent_child = ParentChild.objects.filter(
            Q(parent=spouse_one, child=spouse_two)
            | Q(parent=spouse_two, child=spouse_one)
        ).exists()
        if conflicting_parent_child:
            self.add_error(
                None,
                "Hai người này đang có quan hệ cha/mẹ-con. Hãy gỡ hoặc thay loại quan hệ cũ trước.",
            )
        return cleaned


class ParentChildToMarriageForm(forms.Form):
    outside_person = forms.ChoiceField(label="Người sẽ là người ngoài dòng họ")
    start_year = forms.IntegerField(
        label="Năm bắt đầu",
        min_value=1800,
        max_value=2200,
        required=False,
    )
    end_year = forms.IntegerField(
        label="Năm kết thúc",
        min_value=1800,
        max_value=2200,
        required=False,
    )
    wife_order = forms.IntegerField(
        label="Thứ bậc người vợ",
        min_value=1,
        initial=1,
        help_text="Nhập 1 cho Vợ cả, 2 cho Vợ 2, 3 cho Vợ 3, ...",
    )
    confirm_change = forms.BooleanField(
        label="Tôi hiểu quan hệ cha/mẹ-con hiện tại sẽ bị thay thế",
    )

    def __init__(self, *args, **kwargs):
        self.relationship = kwargs.pop("relationship")
        super().__init__(*args, **kwargs)
        first = self.relationship.parent
        second = self.relationship.child
        self.fields["outside_person"].choices = (
            (str(first.pk), first.full_name),
            (str(second.pk), second.full_name),
        )
        existing_outside = next(
            (person for person in (first, second) if not person.is_clan_member),
            second,
        )
        self.fields["outside_person"].initial = str(existing_outside.pk)
        husband = self._husband()
        if husband:
            self.fields["wife_order"].initial = Marriage.next_wife_order(husband)

    def _husband(self):
        first = self.relationship.parent
        second = self.relationship.child
        if first.gender == Person.Gender.MALE and second.gender == Person.Gender.FEMALE:
            return first
        if second.gender == Person.Gender.MALE and first.gender == Person.Gender.FEMALE:
            return second
        return None

    def clean(self):
        cleaned = super().clean()
        start_year = cleaned.get("start_year")
        end_year = cleaned.get("end_year")
        if start_year and end_year and end_year < start_year:
            self.add_error("end_year", "Năm kết thúc không được nhỏ hơn năm bắt đầu.")

        first = self.relationship.parent
        second = self.relationship.child
        if {first.gender, second.gender} != {
            Person.Gender.MALE,
            Person.Gender.FEMALE,
        }:
            self.add_error(
                None,
                "Quan hệ vợ/chồng phải gồm một người nam và một người nữ.",
            )
        if Marriage.objects.filter(
            Q(spouse_one=first, spouse_two=second)
            | Q(spouse_one=second, spouse_two=first)
        ).exists():
            self.add_error(None, "Hai người này đã có quan hệ vợ/chồng.")

        wife_order = cleaned.get("wife_order")
        husband = self._husband()
        if husband and wife_order:
            marriages = Marriage.objects.filter(
                Q(spouse_one=husband) | Q(spouse_two=husband),
                wife_order=wife_order,
            ).select_related("spouse_one", "spouse_two")
            if any(marriage.wife is not None for marriage in marriages):
                self.add_error(
                    "wife_order",
                    f"{husband.full_name} đã có vợ ở thứ bậc này.",
                )
        return cleaned


class MarriageToParentChildForm(forms.Form):
    parent = forms.ChoiceField(label="Người sẽ là cha hoặc mẹ")
    relationship_type = forms.ChoiceField(
        label="Loại quan hệ cha/mẹ-con",
        choices=ParentChild.RelationshipType.choices,
        initial=ParentChild.RelationshipType.BIOLOGICAL,
    )
    confirm_change = forms.BooleanField(
        label="Tôi hiểu quan hệ vợ/chồng hiện tại sẽ bị thay thế",
    )

    def __init__(self, *args, **kwargs):
        self.marriage = kwargs.pop("marriage")
        super().__init__(*args, **kwargs)
        self.fields["parent"].choices = (
            (str(self.marriage.spouse_one_id), self.marriage.spouse_one.full_name),
            (str(self.marriage.spouse_two_id), self.marriage.spouse_two.full_name),
        )

    def clean(self):
        cleaned = super().clean()
        parent_id = cleaned.get("parent")
        if not parent_id:
            return cleaned
        if str(self.marriage.spouse_one_id) == parent_id:
            parent = self.marriage.spouse_one
            child = self.marriage.spouse_two
        else:
            parent = self.marriage.spouse_two
            child = self.marriage.spouse_one
        cleaned["parent_person"] = parent
        cleaned["child_person"] = child

        if not parent.can_add_children:
            self.add_error("parent", f"Trước mắt không thể thêm con cho {parent.full_name}.")
            return cleaned
        if ParentChild.objects.filter(parent=parent, child=child).exists():
            self.add_error(None, "Hai người này đã có quan hệ cha/mẹ-con.")
            return cleaned
        try:
            ParentChild(parent=parent, child=child).clean()
        except ValidationError as exc:
            self.add_error(None, exc)
        return cleaned


class LinkExistingPersonForm(forms.Form):
    class RelationType:
        PARENT = "parent"
        CHILD = "child"
        SPOUSE = "spouse"
        choices = (
            (PARENT, "Cha hoặc mẹ"),
            (CHILD, "Con"),
            (SPOUSE, "Vợ hoặc chồng"),
        )

    relation_type = forms.ChoiceField(label="Quan hệ", choices=RelationType.choices)
    related_person = ExistingPersonChoiceField(
        label="Người đã có trong gia phả",
        queryset=Person.objects.none(),
        empty_label="Chọn một người",
    )
    wife_order = forms.IntegerField(
        label="Nếu là vợ: đây là vợ thứ mấy?",
        min_value=1,
        initial=1,
        required=False,
        help_text="Chỉ áp dụng khi liên kết vợ: nhập 1 cho Vợ cả, 2 cho Vợ 2, ...",
    )
    parent_child_type = forms.ChoiceField(
        label="Nếu là cha/mẹ hoặc con: loại quan hệ",
        choices=ParentChild.RelationshipType.choices,
        initial=ParentChild.RelationshipType.BIOLOGICAL,
        required=False,
    )

    def __init__(self, *args, **kwargs):
        self.focus_person = kwargs.pop("focus_person")
        super().__init__(*args, **kwargs)
        if self.focus_person.gender == Person.Gender.MALE:
            self.fields["wife_order"].initial = Marriage.next_wife_order(self.focus_person)
        if not self.focus_person.can_add_children:
            self.fields["relation_type"].choices = tuple(
                choice
                for choice in self.RelationType.choices
                if choice[0] != self.RelationType.CHILD
            )
        selected_relation = _selected_value(
            self,
            "relation_type",
            self.initial.get("relation_type") or self.RelationType.PARENT,
        )
        selected_parent_child_type = _selected_value(
            self,
            "parent_child_type",
            self.initial.get("parent_child_type")
            or ParentChild.RelationshipType.BIOLOGICAL,
        )
        active_people = Person.objects.filter(
            deleted_at__isnull=True
        ).exclude(pk=self.focus_person.pk).order_by("full_name", "birth_year")
        valid_ids = [
            person.pk
            for person in active_people
            if self._candidate_is_valid(
                person,
                selected_relation,
                selected_parent_child_type,
            )
        ]
        self.fields["related_person"].queryset = active_people.filter(pk__in=valid_ids)
        self.fields["related_person"].help_text = (
            "Danh sách chỉ hiển thị những người hợp lệ với loại quan hệ đang chọn."
        )

    def _candidate_is_valid(self, candidate, relation, relationship_type):
        if relation == self.RelationType.SPOUSE:
            return _marriage_candidate_is_valid(self.focus_person, candidate)
        if relation == self.RelationType.PARENT:
            return _parent_child_candidate_is_valid(
                candidate,
                self.focus_person,
                relationship_type,
                require_parent_context=True,
            )
        if relation == self.RelationType.CHILD:
            return _parent_child_candidate_is_valid(
                self.focus_person,
                candidate,
                relationship_type,
                require_parent_context=True,
            )
        return False

    def clean(self):
        cleaned = super().clean()
        relation = cleaned.get("relation_type")
        related_person = cleaned.get("related_person")
        if not relation or not related_person:
            return cleaned

        if relation == self.RelationType.SPOUSE:
            if ParentChild.objects.filter(
                Q(parent=self.focus_person, child=related_person)
                | Q(parent=related_person, child=self.focus_person)
            ).exists():
                self.add_error(
                    None,
                    "Hai người này đang có quan hệ cha/mẹ-con. Hãy sửa quan hệ hiện tại trước.",
                )
                return cleaned
            exists = Marriage.objects.filter(
                Q(spouse_one=self.focus_person, spouse_two=related_person)
                | Q(spouse_one=related_person, spouse_two=self.focus_person)
            ).exists()
            if exists:
                self.add_error(None, "Hai người này đã có quan hệ vợ/chồng.")
            if {self.focus_person.gender, related_person.gender} == {
                Person.Gender.MALE,
                Person.Gender.FEMALE,
            }:
                wife_order = cleaned.get("wife_order")
                if not wife_order:
                    husband = (
                        self.focus_person
                        if self.focus_person.gender == Person.Gender.MALE
                        else related_person
                    )
                    cleaned["wife_order"] = Marriage.next_wife_order(husband)
                else:
                    husband = (
                        self.focus_person
                        if self.focus_person.gender == Person.Gender.MALE
                        else related_person
                    )
                    marriages = Marriage.objects.filter(
                        Q(spouse_one=husband) | Q(spouse_two=husband),
                        wife_order=wife_order,
                    ).select_related("spouse_one", "spouse_two")
                    if any(marriage.wife is not None for marriage in marriages):
                        self.add_error(
                            "wife_order",
                            f"{husband.full_name} đã có vợ ở thứ bậc này.",
                        )
            return cleaned

        if relation in (self.RelationType.PARENT, self.RelationType.CHILD):
            parent, child = (
                (related_person, self.focus_person)
                if relation == self.RelationType.PARENT
                else (self.focus_person, related_person)
            )
            if Marriage.objects.filter(
                Q(spouse_one=parent, spouse_two=child)
                | Q(spouse_one=child, spouse_two=parent)
            ).exists():
                self.add_error(
                    None,
                    "Hai người này đang có quan hệ vợ/chồng. Hãy sửa quan hệ hiện tại trước.",
                )
                return cleaned
            if not parent.can_add_children:
                self.add_error(
                    "related_person",
                    f"Trước mắt không thể thêm con cho {parent.full_name}.",
                )
                return cleaned
            if ParentChild.objects.filter(parent=parent, child=child).exists():
                self.add_error(None, f"Quan hệ cha/mẹ-con giữa {parent.full_name} và {child.full_name} đã tồn tại.")
                return cleaned
            try:
                ParentChild(
                    parent=parent,
                    child=child,
                    relationship_type=(
                        cleaned.get("parent_child_type")
                        or ParentChild.RelationshipType.BIOLOGICAL
                    ),
                ).clean()
            except ValidationError as exc:
                self.add_error(None, exc)
            return cleaned

        return cleaned

    def save(self):
        relation = self.cleaned_data["relation_type"]
        related_person = self.cleaned_data["related_person"]
        relationship_type = (
            self.cleaned_data.get("parent_child_type")
            or ParentChild.RelationshipType.BIOLOGICAL
        )
        if relation == self.RelationType.PARENT:
            ParentChild.objects.create(
                parent=related_person,
                child=self.focus_person,
                relationship_type=relationship_type,
            )
        elif relation == self.RelationType.CHILD:
            ParentChild.objects.create(
                parent=self.focus_person,
                child=related_person,
                relationship_type=relationship_type,
            )
        elif relation == self.RelationType.SPOUSE:
            Marriage.objects.create(
                spouse_one=self.focus_person,
                spouse_two=related_person,
                wife_order=self.cleaned_data.get("wife_order") or 1,
            )
        return related_person


class MarriageWifeOrderForm(forms.ModelForm):
    wife_order = forms.IntegerField(
        label="Thứ bậc người vợ",
        min_value=1,
        help_text="Nhập 1 cho Vợ cả, 2 cho Vợ 2, 3 cho Vợ 3, ...",
    )

    class Meta:
        model = Marriage
        fields = ("wife_order",)
