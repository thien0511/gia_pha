import unicodedata
import uuid
from datetime import timedelta
from functools import wraps

from django.contrib import messages
from django.conf import settings as django_settings
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db import DatabaseError
from django.db.models import Q
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.exceptions import ValidationError
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.clickjacking import xframe_options_sameorigin

from .forms import (
    AccountCreateForm,
    AddChildForm,
    AddRelativeForm,
    BackupUploadForm,
    ExcelImportUploadForm,
    LinkExistingPersonForm,
    LoginForm,
    MarriageRelationshipForm,
    MarriageToParentChildForm,
    MarriageWifeOrderForm,
    ParentChildRelationshipForm,
    ParentChildToMarriageForm,
    PersonForm,
    ResetPinForm,
)
from .models import Account, ClanSettings, Marriage, ParentChild, Person
from .user_guide import GUIDE_META, GUIDE_SECTIONS, QUICK_START
from .services.calendar import upcoming_anniversaries
from .services.backup import BackupError, create_backup_bytes, inspect_backup, restore_backup
from .services.excel_import import (
    ExcelImportError,
    create_import_template_bytes,
    create_issue_report_bytes,
    import_workbook,
    inspect_import_workbook,
)
from .services.export_tree import build_tree_pdf_from_png, build_tree_png
from .services.tree import active_people, descendant_generations, family_chart_data, relationships_for


def normalize_search(value):
    normalized = unicodedata.normalize("NFD", value or "")
    normalized = "".join(char for char in normalized if unicodedata.category(char) != "Mn")
    return normalized.replace("đ", "d").replace("Đ", "D").casefold().strip()


def family_admin_required(view_func):
    @wraps(view_func)
    @login_required
    def wrapped(request, *args, **kwargs):
        if not request.user.is_family_admin:
            messages.error(request, "Chức năng này chỉ dành cho quản trị viên.")
            return redirect("genealogy:home")
        return view_func(request, *args, **kwargs)

    return wrapped


def login_view(request):
    if request.user.is_authenticated:
        return redirect("genealogy:home")
    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        phone = form.cleaned_data["phone_number"]
        pin = form.cleaned_data["pin"]
        account = Account.objects.filter(phone_number=phone).first()
        if account and account.is_temporarily_locked:
            form.add_error(None, "Tài khoản đang tạm khóa. Hãy nhờ quản trị viên mở khóa.")
        else:
            user = authenticate(request, phone_number=phone, password=pin)
            if user and user.is_active:
                user.clear_login_failures()
                login(request, user)
                next_url = request.GET.get("next")
                if next_url and url_has_allowed_host_and_scheme(
                    next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
                ):
                    return redirect(next_url)
                return redirect("genealogy:home")
            if account:
                account.register_failed_login()
                if account.is_temporarily_locked:
                    form.add_error(None, "Tài khoản đã tạm khóa sau ba lần nhập sai.")
                else:
                    remaining = 3 - account.failed_login_attempts
                    form.add_error(None, f"Số điện thoại hoặc PIN chưa đúng. Còn {remaining} lần thử.")
            else:
                form.add_error(None, "Số điện thoại hoặc PIN chưa đúng.")
    return render(request, "genealogy/login.html", {"form": form})


@login_required
def logout_view(request):
    if request.method == "POST":
        logout(request)
        return redirect("genealogy:login")
    raise Http404


@login_required
def home(request):
    settings = ClanSettings.load()
    anniversaries = upcoming_anniversaries(days=30)
    return render(
        request,
        "genealogy/home.html",
        {"clan_settings": settings, "anniversaries": anniversaries[:3]},
    )


def user_guide(request):
    return render(
        request,
        "genealogy/user_guide.html",
        {
            "guide_meta": GUIDE_META,
            "quick_start": QUICK_START,
            "guide_sections": GUIDE_SECTIONS,
        },
    )


def user_guide_pdf(request, download=False):
    pdf_path = django_settings.BASE_DIR / "docs" / "HUONG_DAN_SU_DUNG_GIA_PHA.pdf"
    if not pdf_path.is_file():
        raise Http404
    return FileResponse(
        pdf_path.open("rb"),
        as_attachment=download,
        filename="huong-dan-su-dung-gia-pha.pdf",
        content_type="application/pdf",
    )


@login_required
def person_search(request):
    query = request.GET.get("q", "").strip()
    people = list(active_people().prefetch_related("parent_links__parent"))
    if query:
        needle = normalize_search(query)
        people = [
            person
            for person in people
            if needle in normalize_search(f"{person.full_name} {person.familiar_name}")
        ]
    results = []
    for person in people[:50]:
        parents = [
            link.parent for link in person.parent_links.all()
            if link.parent.deleted_at is None
        ]
        results.append({"person": person, "parents": parents})
    return render(
        request,
        "genealogy/search.html",
        {"query": query, "people": people[:50], "results": results},
    )


@login_required
def person_profile(request, person_id):
    person = get_object_or_404(active_people(), pk=person_id)
    is_root_person = ClanSettings.load().root_person_id == person.pk
    return render(
        request,
        "genealogy/profile.html",
        {
            "person": person,
            "is_root_person": is_root_person,
            **relationships_for(person),
        },
    )


@xframe_options_sameorigin
@login_required
def family_tree(request):
    settings = ClanSettings.load()
    focus_id = request.GET.get("focus")
    focus = active_people().filter(pk=focus_id).first() if focus_id else None
    if not focus:
        focus = settings.root_person or request.user.linked_person or active_people().first()
    chart_data = family_chart_data(settings.root_person)
    context = {
        "clan_settings": settings,
        "focus": focus,
        "generations": descendant_generations(settings.root_person, max_generations=5),
        "chart_data": chart_data,
        "has_adoptive_relationships": any(
            row["data"].get("adopted") for row in chart_data
        ),
    }
    if focus:
        context.update(relationships_for(focus))
    return render(request, "genealogy/tree.html", context)


@login_required
def anniversaries(request):
    items = upcoming_anniversaries(days=30)
    groups = {
        "Hôm nay": [item for item in items if item.days_until == 0],
        "7 ngày tới": [item for item in items if 0 < item.days_until <= 7],
        "30 ngày tới": [item for item in items if 7 < item.days_until <= 30],
    }
    return render(request, "genealogy/anniversaries.html", {"groups": groups})


@family_admin_required
def admin_family(request):
    query = request.GET.get("q", "").strip()
    people = list(active_people())
    if query:
        needle = normalize_search(query)
        people = [person for person in people if needle in normalize_search(person.full_name)]
    deleted_people = Person.objects.filter(deleted_at__isnull=False).order_by("-deleted_at")
    settings = ClanSettings.load()
    return render(
        request,
        "genealogy/admin_family.html",
        {"people": people, "deleted_people": deleted_people, "query": query, "clan_settings": settings},
    )


@family_admin_required
def add_child(request, person_id=None):
    focus_person = get_object_or_404(active_people(), pk=person_id) if person_id else None
    if focus_person and not focus_person.can_add_children:
        raise Http404
    form = AddChildForm(request.POST or None, focus_person=focus_person)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            child = Person.objects.create(
                full_name=form.cleaned_data["full_name"],
                familiar_name=form.cleaned_data["familiar_name"],
                birth_year=form.cleaned_data["birth_year"],
                gender=form.cleaned_data["gender"],
            )
            for parent in (form.cleaned_data.get("father"), form.cleaned_data.get("mother")):
                if parent:
                    ParentChild.objects.create(
                        parent=parent,
                        child=child,
                        relationship_type=(
                            form.cleaned_data.get("relationship_type")
                            or ParentChild.RelationshipType.BIOLOGICAL
                        ),
                    )
        messages.success(request, f"Đã thêm {child.full_name} vào cây gia phả.")
        return redirect("genealogy:person_profile", person_id=child.pk)

    active_women = list(
        active_people().filter(
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        ).order_by("full_name")
    )
    mother_choices = {
        "all": [
            {"value": str(person.pk), "label": person.full_name}
            for person in active_women
        ],
        "by_father": {},
    }
    for father in active_people().filter(
        gender=Person.Gender.MALE,
        is_clan_member=True,
    ):
        mother_choices["by_father"][str(father.pk)] = [
            {"value": str(person.pk), "label": person.full_name}
            for person in AddChildForm._wives_of(father)
        ]

    return render(
        request,
        "genealogy/add_child.html",
        {
            "form": form,
            "focus_person": focus_person,
            "mother_choices": mother_choices,
        },
    )


@family_admin_required
def restore_person(request, person_id):
    if request.method != "POST":
        raise Http404
    person = get_object_or_404(Person, pk=person_id, deleted_at__isnull=False)
    person.restore()
    messages.success(request, f"Đã khôi phục hồ sơ {person.full_name}.")
    return redirect("genealogy:admin_family")


@family_admin_required
def edit_person(request, person_id):
    person = get_object_or_404(active_people(), pk=person_id)
    form = PersonForm(request.POST or None, request.FILES or None, instance=person)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Đã cập nhật hồ sơ {person.full_name}.")
        return redirect("genealogy:person_profile", person_id=person.pk)
    return render(request, "genealogy/edit_person.html", {"form": form, "person": person})


@family_admin_required
def create_person(request):
    form = PersonForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        person = form.save()
        settings = ClanSettings.load()
        if person.can_be_root_person and not settings.root_person:
            settings.root_person = person
            settings.save(update_fields=["root_person"])
            messages.success(request, f"Đã thêm {person.full_name} và chọn làm thủy tổ đầu tiên.")
        else:
            messages.success(request, f"Đã thêm hồ sơ {person.full_name}.")
        return redirect("genealogy:person_profile", person_id=person.pk)
    return render(request, "genealogy/edit_person.html", {"form": form, "person": None})


@family_admin_required
def delete_person(request, person_id):
    person = get_object_or_404(active_people(), pk=person_id)
    if request.method == "POST":
        person.soft_delete()
        messages.success(request, f"Đã chuyển hồ sơ {person.full_name} vào thùng rác.")
        return redirect("genealogy:admin_family")
    return render(request, "genealogy/confirm_delete.html", {"person": person})


@family_admin_required
def export_backup(request):
    payload = create_backup_bytes()
    now = timezone.now()
    settings = ClanSettings.load()
    settings.last_backup_at = now
    settings.save(update_fields=["last_backup_at"])
    filename = now.strftime("gia-pha-backup-%Y%m%d-%H%M.zip")
    response = HttpResponse(payload, content_type="application/zip")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@family_admin_required
def backup_manage(request):
    form = BackupUploadForm()
    preview = None
    pending_name = request.session.get("pending_backup_name")
    action = request.POST.get("action") if request.method == "POST" else None

    if action == "upload":
        form = BackupUploadForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded = form.cleaned_data["backup_file"]
            data = uploaded.read()
            try:
                preview = inspect_backup(data)
            except BackupError as exc:
                form.add_error("backup_file", str(exc))
            else:
                if pending_name and default_storage.exists(pending_name):
                    default_storage.delete(pending_name)
                pending_name = default_storage.save(
                    f"backup_uploads/{uuid.uuid4()}.zip", ContentFile(data)
                )
                request.session["pending_backup_name"] = pending_name
                request.session["pending_backup_preview"] = preview
    elif action == "cancel":
        if pending_name and default_storage.exists(pending_name):
            default_storage.delete(pending_name)
        request.session.pop("pending_backup_name", None)
        request.session.pop("pending_backup_preview", None)
        messages.info(request, "Đã hủy khôi phục. Dữ liệu hiện tại không thay đổi.")
        return redirect("genealogy:backup_manage")
    elif action == "confirm":
        if not pending_name or not default_storage.exists(pending_name):
            messages.error(request, "Tệp chờ khôi phục không còn tồn tại. Hãy chọn lại tệp ZIP.")
            return redirect("genealogy:backup_manage")
        with default_storage.open(pending_name, "rb") as source:
            data = source.read()
        current = create_backup_bytes()
        safety_name = timezone.now().strftime("backups/truoc-khoi-phuc-%Y%m%d-%H%M%S.zip")
        default_storage.save(safety_name, ContentFile(current))
        try:
            result = restore_backup(data, request.user)
        except (BackupError, DatabaseError, KeyError, OSError, ValueError) as exc:
            messages.error(request, f"Không thể khôi phục: {exc}. Dữ liệu cũ được giữ nguyên.")
        else:
            default_storage.delete(pending_name)
            request.session.pop("pending_backup_name", None)
            request.session.pop("pending_backup_preview", None)
            messages.success(
                request,
                f"Đã khôi phục {result['counts']['People']} người. Một bản an toàn của dữ liệu cũ đã được lưu.",
            )
            return redirect("genealogy:backup_manage")

    if preview is None and pending_name:
        preview = request.session.get("pending_backup_preview")
    settings = ClanSettings.load()
    backup_overdue = not settings.last_backup_at or settings.last_backup_at < timezone.now() - timedelta(days=7)
    return render(
        request,
        "genealogy/backup.html",
        {"form": form, "preview": preview, "clan_settings": settings, "backup_overdue": backup_overdue},
    )


def _clear_excel_import_session(request):
    for session_key in ("pending_excel_import", "excel_import_report"):
        storage_name = request.session.pop(session_key, None)
        if storage_name and default_storage.exists(storage_name):
            default_storage.delete(storage_name)
    request.session.pop("pending_excel_preview", None)


@family_admin_required
def download_excel_import_template(request):
    include_existing = request.GET.get("mode") != "blank"
    payload = create_import_template_bytes(include_existing=include_existing)
    filename = (
        "mau-nhap-gia-pha-bo-sung.xlsx"
        if include_existing
        else "mau-nhap-gia-pha-moi.xlsx"
    )
    response = HttpResponse(
        payload,
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@family_admin_required
def download_excel_import_report(request):
    report_name = request.session.get("excel_import_report")
    if not report_name or not default_storage.exists(report_name):
        raise Http404
    return FileResponse(
        default_storage.open(report_name, "rb"),
        as_attachment=True,
        filename="bao-cao-kiem-tra-import.xlsx",
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@family_admin_required
def excel_import_manage(request):
    form = ExcelImportUploadForm()
    preview = None
    pending_name = request.session.get("pending_excel_import")
    action = request.POST.get("action") if request.method == "POST" else None

    if action == "upload":
        form = ExcelImportUploadForm(request.POST, request.FILES)
        if form.is_valid():
            data = form.cleaned_data["excel_file"].read()
            _clear_excel_import_session(request)
            try:
                plan = inspect_import_workbook(data)
            except ExcelImportError as exc:
                form.add_error("excel_file", str(exc))
            else:
                preview = plan.preview
                if plan.issues:
                    report_name = default_storage.save(
                        f"import_reports/{uuid.uuid4()}.xlsx",
                        ContentFile(create_issue_report_bytes(plan.issues)),
                    )
                    request.session["excel_import_report"] = report_name
                if not plan.has_errors:
                    pending_name = default_storage.save(
                        f"import_uploads/{uuid.uuid4()}.xlsx", ContentFile(data)
                    )
                    request.session["pending_excel_import"] = pending_name
                    request.session["pending_excel_preview"] = preview
    elif action == "cancel":
        _clear_excel_import_session(request)
        messages.info(request, "Đã hủy nhập Excel. Dữ liệu hiện tại không thay đổi.")
        return redirect("genealogy:excel_import_manage")
    elif action == "confirm":
        if not pending_name or not default_storage.exists(pending_name):
            messages.error(request, "File chờ nhập không còn tồn tại. Hãy tải file lên lại.")
            return redirect("genealogy:excel_import_manage")
        with default_storage.open(pending_name, "rb") as source:
            data = source.read()
        try:
            plan = inspect_import_workbook(data)
        except ExcelImportError as exc:
            messages.error(request, f"Không thể kiểm tra lại file: {exc}")
            return redirect("genealogy:excel_import_manage")
        if plan.has_errors:
            preview = plan.preview
            messages.error(request, "Dữ liệu đã thay đổi từ lần kiểm tra trước; chưa nhập bản ghi nào.")
        else:
            safety_name = timezone.now().strftime(
                "backups/truoc-nhap-excel-%Y%m%d-%H%M%S.zip"
            )
            default_storage.save(safety_name, ContentFile(create_backup_bytes()))
            try:
                result = import_workbook(data)
            except (ExcelImportError, DatabaseError, ValidationError, KeyError, ValueError) as exc:
                messages.error(
                    request,
                    f"Không thể nhập Excel: {exc}. Dữ liệu cũ được giữ nguyên.",
                )
            else:
                _clear_excel_import_session(request)
                messages.success(
                    request,
                    "Đã nhập "
                    f"{result['counts']['people']} người, "
                    f"{result['counts']['parents']} quan hệ cha/mẹ-con và "
                    f"{result['counts']['marriages']} quan hệ vợ/chồng. "
                    "Một bản sao lưu an toàn đã được tạo trước khi nhập.",
                )
                return redirect("genealogy:admin_family")

    if preview is None and pending_name:
        preview = request.session.get("pending_excel_preview")
    return render(
        request,
        "genealogy/import_excel.html",
        {
            "form": form,
            "preview": preview,
            "has_report": bool(request.session.get("excel_import_report")),
            "has_pending": bool(request.session.get("pending_excel_import")),
        },
    )


@family_admin_required
def account_list(request):
    accounts = Account.objects.select_related("linked_person").order_by("role", "first_name", "phone_number")
    return render(request, "genealogy/account_list.html", {"accounts": accounts})


@family_admin_required
def account_create(request):
    form = AccountCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if Account.objects.count() >= 10:
            form.add_error(None, "MVP hỗ trợ tối đa 10 tài khoản. Hãy khóa hoặc xoá tài khoản không dùng trước.")
        else:
            account = Account.objects.create_user(
                phone_number=form.cleaned_data["phone_number"],
                password=form.cleaned_data["pin"],
                first_name=form.cleaned_data["first_name"],
                role=form.cleaned_data["role"],
                linked_person=form.cleaned_data.get("linked_person"),
                is_staff=form.cleaned_data["role"] == Account.Role.ADMIN,
            )
            messages.success(request, f"Đã tạo tài khoản cho {account.first_name}.")
            return redirect("genealogy:account_list")
    return render(request, "genealogy/account_form.html", {"form": form})


@family_admin_required
def account_reset_pin(request, account_id):
    account = get_object_or_404(Account, pk=account_id)
    form = ResetPinForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        account.set_password(form.cleaned_data["pin"])
        account.failed_login_attempts = 0
        account.locked_until = None
        account.save(update_fields=["password", "failed_login_attempts", "locked_until"])
        if account.pk == request.user.pk:
            update_session_auth_hash(request, account)
        messages.success(request, f"Đã đặt PIN mới cho {account.first_name or account.phone_number}.")
        return redirect("genealogy:account_list")
    return render(request, "genealogy/reset_pin.html", {"form": form, "account": account})


@family_admin_required
def account_toggle_active(request, account_id):
    if request.method != "POST":
        raise Http404
    account = get_object_or_404(Account, pk=account_id)
    if account.pk == request.user.pk:
        messages.error(request, "Không thể tự khóa tài khoản đang đăng nhập.")
        return redirect("genealogy:account_list")
    account.is_active = not account.is_active
    if account.is_active:
        account.failed_login_attempts = 0
        account.locked_until = None
    account.save(update_fields=["is_active", "failed_login_attempts", "locked_until"])
    state = "mở khóa" if account.is_active else "khóa"
    messages.success(request, f"Đã {state} tài khoản {account.first_name or account.phone_number}.")
    return redirect("genealogy:account_list")


@family_admin_required
def account_unlock_attempts(request, account_id):
    if request.method != "POST":
        raise Http404
    account = get_object_or_404(Account, pk=account_id)
    account.clear_login_failures()
    messages.success(request, f"Đã bỏ khóa tạm thời cho {account.first_name or account.phone_number}.")
    return redirect("genealogy:account_list")


@family_admin_required
def add_relative(request, person_id):
    focus_person = get_object_or_404(active_people(), pk=person_id)
    form = AddRelativeForm(request.POST or None, focus_person=focus_person)
    if request.method == "POST" and form.is_valid():
        relation = form.cleaned_data["relation_type"]
        with transaction.atomic():
            relative = Person.objects.create(
                full_name=form.cleaned_data["full_name"],
                familiar_name=form.cleaned_data["familiar_name"],
                birth_year=form.cleaned_data["birth_year"],
                gender=form.cleaned_data["gender"],
                is_clan_member=(
                    not focus_person.is_clan_member
                    if relation == AddRelativeForm.RelationType.SPOUSE
                    else focus_person.is_clan_member
                ),
            )
            if relation == AddRelativeForm.RelationType.PARENT:
                ParentChild.objects.create(
                    parent=relative,
                    child=focus_person,
                    relationship_type=(
                        form.cleaned_data.get("parent_child_type")
                        or ParentChild.RelationshipType.BIOLOGICAL
                    ),
                )
            elif relation == AddRelativeForm.RelationType.SPOUSE:
                Marriage.objects.create(
                    spouse_one=focus_person,
                    spouse_two=relative,
                    wife_order=form.cleaned_data.get("wife_order") or 1,
                )
            else:
                for parent_link in focus_person.parent_links.select_related("parent"):
                    ParentChild.objects.create(
                        parent=parent_link.parent,
                        child=relative,
                        relationship_type=parent_link.relationship_type,
                    )
        relation_label = dict(AddRelativeForm.RelationType.choices)[relation].lower()
        messages.success(
            request,
            f"Đã thêm {relative.full_name} là {relation_label} của {focus_person.full_name}.",
        )
        return redirect("genealogy:person_profile", person_id=relative.pk)
    return render(request, "genealogy/add_relative.html", {"form": form, "person": focus_person})


@family_admin_required
def link_existing_person(request, person_id):
    focus_person = get_object_or_404(active_people(), pk=person_id)
    initial = {
        key: request.GET[key]
        for key in ("relation_type", "parent_child_type")
        if request.GET.get(key)
    }
    form = LinkExistingPersonForm(
        request.POST or None,
        focus_person=focus_person,
        initial=initial,
    )
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            related_person = form.save()
        relation = form.cleaned_data["relation_type"]
        relation_label = dict(LinkExistingPersonForm.RelationType.choices)[relation].lower()
        messages.success(
            request,
            f"Đã liên kết {related_person.full_name} là {relation_label} của {focus_person.full_name}.",
        )
        return redirect("genealogy:person_profile", person_id=focus_person.pk)
    return render(
        request,
        "genealogy/link_existing_person.html",
        {"form": form, "person": focus_person},
    )


@family_admin_required
def edit_parent_child_relationship(request, person_id, relationship_id):
    person = get_object_or_404(active_people(), pk=person_id)
    relationship = get_object_or_404(
        ParentChild.objects.select_related("parent", "child"),
        Q(parent=person) | Q(child=person),
        pk=relationship_id,
    )
    initial = {
        key: request.GET[key]
        for key in ("parent", "child", "relationship_type")
        if request.GET.get(key)
    }
    form = ParentChildRelationshipForm(
        request.POST or None,
        instance=relationship,
        initial=initial,
    )
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            relationship = form.save()
        messages.success(
            request,
            f"Đã cập nhật quan hệ giữa {relationship.parent.full_name} và "
            f"{relationship.child.full_name}.",
        )
        return redirect("genealogy:person_profile", person_id=person.pk)
    return render(
        request,
        "genealogy/edit_parent_child_relationship.html",
        {"form": form, "person": person, "relationship": relationship},
    )


@family_admin_required
def delete_parent_child_relationship(request, person_id, relationship_id):
    person = get_object_or_404(active_people(), pk=person_id)
    relationship = get_object_or_404(
        ParentChild.objects.select_related("parent", "child"),
        Q(parent=person) | Q(child=person),
        pk=relationship_id,
    )
    if request.method == "POST":
        parent_name = relationship.parent.full_name
        child_name = relationship.child.full_name
        with transaction.atomic():
            relationship.delete()
        messages.success(
            request,
            f"Đã gỡ quan hệ cha/mẹ-con giữa {parent_name} và {child_name}. "
            "Hai hồ sơ vẫn được giữ nguyên.",
        )
        return redirect("genealogy:person_profile", person_id=person.pk)
    return render(
        request,
        "genealogy/confirm_delete_relationship.html",
        {
            "person": person,
            "relationship": relationship,
            "relationship_kind": "parent_child",
            "first_person": relationship.parent,
            "second_person": relationship.child,
            "relationship_label": relationship.get_relationship_type_display(),
        },
    )


@family_admin_required
def edit_marriage_relationship(request, person_id, marriage_id):
    person = get_object_or_404(active_people(), pk=person_id)
    marriage = get_object_or_404(
        Marriage.objects.select_related("spouse_one", "spouse_two"),
        Q(spouse_one=person) | Q(spouse_two=person),
        pk=marriage_id,
    )
    initial = {
        key: request.GET[key]
        for key in ("spouse_one", "spouse_two")
        if request.GET.get(key)
    }
    form = MarriageRelationshipForm(
        request.POST or None,
        instance=marriage,
        initial=initial,
    )
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            marriage = form.save()
        messages.success(
            request,
            f"Đã cập nhật quan hệ vợ/chồng giữa {marriage.spouse_one.full_name} và "
            f"{marriage.spouse_two.full_name}.",
        )
        return redirect("genealogy:person_profile", person_id=person.pk)
    return render(
        request,
        "genealogy/edit_marriage_relationship.html",
        {"form": form, "person": person, "marriage": marriage},
    )


@family_admin_required
def delete_marriage_relationship(request, person_id, marriage_id):
    person = get_object_or_404(active_people(), pk=person_id)
    marriage = get_object_or_404(
        Marriage.objects.select_related("spouse_one", "spouse_two"),
        Q(spouse_one=person) | Q(spouse_two=person),
        pk=marriage_id,
    )
    if request.method == "POST":
        spouse_one_name = marriage.spouse_one.full_name
        spouse_two_name = marriage.spouse_two.full_name
        with transaction.atomic():
            marriage.delete()
        messages.success(
            request,
            f"Đã gỡ quan hệ vợ/chồng giữa {spouse_one_name} và {spouse_two_name}. "
            "Hai hồ sơ vẫn được giữ nguyên.",
        )
        return redirect("genealogy:person_profile", person_id=person.pk)
    return render(
        request,
        "genealogy/confirm_delete_relationship.html",
        {
            "person": person,
            "relationship": marriage,
            "relationship_kind": "marriage",
            "first_person": marriage.spouse_one,
            "second_person": marriage.spouse_two,
            "relationship_label": "Vợ/chồng",
        },
    )


@family_admin_required
def convert_parent_child_to_marriage(request, person_id, relationship_id):
    person = get_object_or_404(active_people(), pk=person_id)
    relationship = get_object_or_404(
        ParentChild.objects.select_related("parent", "child"),
        Q(parent=person) | Q(child=person),
        pk=relationship_id,
    )
    form = ParentChildToMarriageForm(
        request.POST or None,
        relationship=relationship,
    )
    if request.method == "POST" and form.is_valid():
        first = relationship.parent
        second = relationship.child
        outside_person_id = form.cleaned_data["outside_person"]
        with transaction.atomic():
            relationship.delete()
            for spouse in (first, second):
                should_be_clan_member = str(spouse.pk) != outside_person_id
                if spouse.is_clan_member != should_be_clan_member:
                    spouse.is_clan_member = should_be_clan_member
                    spouse.save(update_fields=["is_clan_member", "updated_at"])
            Marriage.objects.create(
                spouse_one=first,
                spouse_two=second,
                start_year=form.cleaned_data.get("start_year"),
                end_year=form.cleaned_data.get("end_year"),
                wife_order=form.cleaned_data["wife_order"],
            )
        messages.success(
            request,
            f"Đã thay quan hệ cha/mẹ-con giữa {first.full_name} và {second.full_name} "
            "thành quan hệ vợ/chồng.",
        )
        return redirect("genealogy:person_profile", person_id=person.pk)
    return render(
        request,
        "genealogy/convert_relationship.html",
        {
            "form": form,
            "person": person,
            "first_person": relationship.parent,
            "second_person": relationship.child,
            "old_relationship_label": "Cha/mẹ-con",
            "new_relationship_label": "Vợ/chồng",
        },
    )


@family_admin_required
def convert_marriage_to_parent_child(request, person_id, marriage_id):
    person = get_object_or_404(active_people(), pk=person_id)
    marriage = get_object_or_404(
        Marriage.objects.select_related("spouse_one", "spouse_two"),
        Q(spouse_one=person) | Q(spouse_two=person),
        pk=marriage_id,
    )
    form = MarriageToParentChildForm(request.POST or None, marriage=marriage)
    if request.method == "POST" and form.is_valid():
        parent = form.cleaned_data["parent_person"]
        child = form.cleaned_data["child_person"]
        with transaction.atomic():
            marriage.delete()
            ParentChild.objects.create(
                parent=parent,
                child=child,
                relationship_type=form.cleaned_data["relationship_type"],
            )
        messages.success(
            request,
            f"Đã thay quan hệ vợ/chồng giữa {parent.full_name} và {child.full_name} "
            "thành quan hệ cha/mẹ-con.",
        )
        return redirect("genealogy:person_profile", person_id=person.pk)
    return render(
        request,
        "genealogy/convert_relationship.html",
        {
            "form": form,
            "person": person,
            "first_person": marriage.spouse_one,
            "second_person": marriage.spouse_two,
            "old_relationship_label": "Vợ/chồng",
            "new_relationship_label": "Cha/mẹ-con",
        },
    )


@family_admin_required
def edit_wife_order(request, person_id, marriage_id):
    person = get_object_or_404(active_people(), pk=person_id)
    marriage = get_object_or_404(
        Marriage.objects.select_related("spouse_one", "spouse_two"),
        Q(spouse_one=person) | Q(spouse_two=person),
        pk=marriage_id,
    )
    wife = marriage.wife
    husband = marriage.husband
    if wife is None or husband is None:
        raise Http404
    form = MarriageWifeOrderForm(request.POST or None, instance=marriage)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(
            request,
            f"Đã cập nhật {wife.full_name} thành {marriage.wife_order_label.lower()} của {husband.full_name}.",
        )
        return redirect("genealogy:person_profile", person_id=person.pk)
    return render(
        request,
        "genealogy/edit_wife_order.html",
        {
            "form": form,
            "person": person,
            "wife": wife,
            "husband": husband,
            "marriage": marriage,
        },
    )


@family_admin_required
def set_root_person(request, person_id):
    if request.method != "POST":
        raise Http404
    person = get_object_or_404(active_people(), pk=person_id, is_clan_member=True)
    if not person.can_be_root_person:
        raise Http404
    settings = ClanSettings.load()
    settings.root_person = person
    settings.save(update_fields=["root_person"])
    messages.success(request, f"Đã chọn {person.full_name} làm thủy tổ của cây.")
    return redirect("genealogy:person_profile", person_id=person.pk)


@login_required
def export_tree_png(request):
    settings = ClanSettings.load()
    focus_id = request.GET.get("focus")
    root = active_people().filter(pk=focus_id).first() if focus_id else settings.root_person
    if not root:
        messages.error(request, "Chưa có thủy tổ hoặc nhánh để xuất.")
        return redirect("genealogy:tree")
    payload = build_tree_png(root, settings.clan_name)
    filename = f"cay-gia-pha-{str(root.pk)[:8]}.png"
    response = HttpResponse(payload, content_type="image/png")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@login_required
def export_tree_pdf(request):
    if request.method != "POST":
        raise Http404
    uploaded = request.FILES.get("tree_image")
    if not uploaded:
        return HttpResponse("Thiếu ảnh sơ đồ để xuất PDF.", status=400)
    try:
        render_dpi = float(request.POST.get("render_dpi", "144"))
        payload = build_tree_pdf_from_png(uploaded.read(), resolution=render_dpi)
    except (TypeError, ValueError) as exc:
        return HttpResponse(str(exc), status=400)

    focus_id = request.POST.get("focus", "")
    try:
        suffix = str(uuid.UUID(focus_id))[:8]
    except (AttributeError, ValueError):
        suffix = timezone.now().strftime("%Y%m%d")
    response = HttpResponse(payload, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="cay-gia-pha-{suffix}.pdf"'
    return response


@family_admin_required
def responsive_qa(request):
    if not django_settings.DEBUG:
        raise Http404
    return render(request, "genealogy/responsive_qa.html")
