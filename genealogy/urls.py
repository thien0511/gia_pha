from django.urls import path

from . import views


app_name = "genealogy"

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("", views.home, name="home"),
    path("huong-dan/", views.user_guide, name="user_guide"),
    path("huong-dan/pdf/", views.user_guide_pdf, name="user_guide_pdf"),
    path(
        "huong-dan/tai-ve/",
        views.user_guide_pdf,
        {"download": True},
        name="user_guide_download",
    ),
    path("tree/", views.family_tree, name="tree"),
    path("people/search/", views.person_search, name="person_search"),
    path("people/<uuid:person_id>/", views.person_profile, name="person_profile"),
    path("anniversaries/", views.anniversaries, name="anniversaries"),
    path("admin-family/", views.admin_family, name="admin_family"),
    path("admin-family/import-excel/", views.excel_import_manage, name="excel_import_manage"),
    path(
        "admin-family/import-excel/template/",
        views.download_excel_import_template,
        name="download_excel_import_template",
    ),
    path(
        "admin-family/import-excel/report/",
        views.download_excel_import_report,
        name="download_excel_import_report",
    ),
    path("admin-family/add-child/", views.add_child, name="add_child"),
    path("admin-family/<uuid:person_id>/add-child/", views.add_child, name="add_child_for_person"),
    path("admin-family/<uuid:person_id>/edit/", views.edit_person, name="edit_person"),
    path("admin-family/people/create/", views.create_person, name="create_person"),
    path("admin-family/<uuid:person_id>/delete/", views.delete_person, name="delete_person"),
    path("admin-family/<uuid:person_id>/restore/", views.restore_person, name="restore_person"),
    path("backup/", views.backup_manage, name="backup_manage"),
    path("backup/export/", views.export_backup, name="export_backup"),
    path("admin-family/accounts/", views.account_list, name="account_list"),
    path("admin-family/accounts/create/", views.account_create, name="account_create"),
    path("admin-family/accounts/<int:account_id>/pin/", views.account_reset_pin, name="account_reset_pin"),
    path("admin-family/accounts/<int:account_id>/toggle/", views.account_toggle_active, name="account_toggle_active"),
    path("admin-family/accounts/<int:account_id>/unlock/", views.account_unlock_attempts, name="account_unlock_attempts"),
    path("admin-family/<uuid:person_id>/add-relative/", views.add_relative, name="add_relative"),
    path(
        "admin-family/<uuid:person_id>/link-existing/",
        views.link_existing_person,
        name="link_existing_person",
    ),
    path(
        "admin-family/<uuid:person_id>/parent-child/<int:relationship_id>/edit/",
        views.edit_parent_child_relationship,
        name="edit_parent_child_relationship",
    ),
    path(
        "admin-family/<uuid:person_id>/parent-child/<int:relationship_id>/delete/",
        views.delete_parent_child_relationship,
        name="delete_parent_child_relationship",
    ),
    path(
        "admin-family/<uuid:person_id>/parent-child/<int:relationship_id>/convert-to-marriage/",
        views.convert_parent_child_to_marriage,
        name="convert_parent_child_to_marriage",
    ),
    path(
        "admin-family/<uuid:person_id>/marriages/<int:marriage_id>/edit/",
        views.edit_marriage_relationship,
        name="edit_marriage_relationship",
    ),
    path(
        "admin-family/<uuid:person_id>/marriages/<int:marriage_id>/delete/",
        views.delete_marriage_relationship,
        name="delete_marriage_relationship",
    ),
    path(
        "admin-family/<uuid:person_id>/marriages/<int:marriage_id>/convert-to-parent-child/",
        views.convert_marriage_to_parent_child,
        name="convert_marriage_to_parent_child",
    ),
    path(
        "admin-family/<uuid:person_id>/marriages/<int:marriage_id>/wife-order/",
        views.edit_wife_order,
        name="edit_wife_order",
    ),
    path("admin-family/<uuid:person_id>/set-root/", views.set_root_person, name="set_root_person"),
    path("tree/export.png", views.export_tree_png, name="export_tree_png"),
    path("tree/export.pdf", views.export_tree_pdf, name="export_tree_pdf"),
    path("qa/responsive/", views.responsive_qa, name="responsive_qa"),
]
