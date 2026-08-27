from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Account, ClanSettings, Marriage, ParentChild, Person


@admin.register(Account)
class AccountAdmin(UserAdmin):
    ordering = ("phone_number",)
    list_display = ("phone_number", "first_name", "role", "is_active", "locked_until")
    search_fields = ("phone_number", "first_name", "last_name")
    fieldsets = (
        (None, {"fields": ("phone_number", "password")}),
        ("Thông tin", {"fields": ("first_name", "last_name", "linked_person", "role")}),
        ("Quyền", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Khóa đăng nhập", {"fields": ("failed_login_attempts", "locked_until")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("phone_number", "first_name", "role", "password1", "password2")}),
    )


@admin.register(Person)
class PersonAdmin(admin.ModelAdmin):
    list_display = ("full_name", "birth_year", "death_year", "gender", "is_clan_member", "deleted_at")
    list_filter = ("gender", "is_clan_member", "memorial_calendar")
    search_fields = ("full_name", "familiar_name", "hometown")


@admin.register(ParentChild)
class ParentChildAdmin(admin.ModelAdmin):
    list_display = ("parent", "child", "relationship_type")
    list_filter = ("relationship_type",)
    search_fields = ("parent__full_name", "child__full_name")


@admin.register(Marriage)
class MarriageAdmin(admin.ModelAdmin):
    list_display = ("spouse_one", "spouse_two", "wife_order", "start_year", "end_year")
    list_editable = ("wife_order",)


admin.site.register(ClanSettings)
