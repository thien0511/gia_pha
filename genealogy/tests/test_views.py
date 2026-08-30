import io
from pathlib import Path

from django.contrib.staticfiles import finders
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from genealogy.models import Account, ClanSettings, Marriage, ParentChild, Person


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ViewTests(TestCase):
    def setUp(self):
        self.father = Person.objects.create(full_name="Nguyễn Văn Minh", gender=Person.Gender.MALE, birth_year=1950)
        self.viewer = Account.objects.create_user(
            phone_number="0912345678", password="123456", first_name="Bác Minh", linked_person=self.father
        )
        self.admin = Account.objects.create_user(
            phone_number="0987000000", password="654321", first_name="Quản trị", role=Account.Role.ADMIN
        )

    def login(self, phone="0912345678", pin="123456"):
        return self.client.post(reverse("genealogy:login"), {"phone_number": phone, "pin": pin})

    @override_settings(
        APP_NAME="Gia phả thử nghiệm",
        APP_VERSION="2.3.4",
        APP_COPYRIGHT_HOLDER="Dòng họ Nguyễn",
    )
    def test_application_info_is_shown_on_public_and_authenticated_pages(self):
        login_response = self.client.get(reverse("genealogy:login"))
        self.assertContains(login_response, "Gia phả thử nghiệm")
        self.assertContains(login_response, "Phiên bản 2.3.4")
        self.assertContains(login_response, "Dòng họ Nguyễn. Bảo lưu mọi quyền.")

        self.login()
        home_response = self.client.get(reverse("genealogy:home"))
        self.assertContains(home_response, 'aria-label="Thông tin ứng dụng"')
        self.assertContains(home_response, "Phiên bản 2.3.4")

    def test_viewer_can_login_and_search_without_accents(self):
        response = self.login()
        self.assertRedirects(response, reverse("genealogy:home"))
        response = self.client.get(reverse("genealogy:person_search"), {"q": "Nguyen Van Minh"})
        self.assertContains(response, "Nguyễn Văn Minh")

    def test_user_guide_is_available_before_and_after_login(self):
        guide_url = reverse("genealogy:user_guide")
        anonymous_response = self.client.get(guide_url)
        self.assertEqual(anonymous_response.status_code, 200)
        self.assertContains(anonymous_response, "Bắt đầu trong 4 bước")
        self.assertContains(anonymous_response, "Tải PDF về máy")
        self.assertNotContains(anonymous_response, "('id',")

        login_response = self.client.get(reverse("genealogy:login"))
        self.assertContains(login_response, guide_url)

        self.login()
        home_response = self.client.get(reverse("genealogy:home"))
        self.assertContains(home_response, "Hướng dẫn sử dụng")
        self.assertContains(home_response, guide_url)

    def test_user_guide_pdf_can_be_opened_or_downloaded(self):
        expected_pdf = Path(__file__).resolve().parents[2] / "docs" / "HUONG_DAN_SU_DUNG_GIA_PHA.pdf"
        self.assertTrue(expected_pdf.is_file())

        inline_response = self.client.get(reverse("genealogy:user_guide_pdf"))
        inline_payload = b"".join(inline_response.streaming_content)
        self.assertEqual(inline_response.status_code, 200)
        self.assertEqual(inline_response["Content-Type"], "application/pdf")
        self.assertIn("inline", inline_response["Content-Disposition"])
        self.assertTrue(inline_payload.startswith(b"%PDF"))

        download_response = self.client.get(reverse("genealogy:user_guide_download"))
        download_payload = b"".join(download_response.streaming_content)
        self.assertEqual(download_response.status_code, 200)
        self.assertIn("attachment", download_response["Content-Disposition"])
        self.assertIn("huong-dan-su-dung-gia-pha.pdf", download_response["Content-Disposition"])
        self.assertTrue(download_payload.startswith(b"%PDF"))

    def test_tree_from_home_focuses_root_person_instead_of_linked_person(self):
        root = Person.objects.create(
            full_name="Nguyễn Văn Thủy Tổ",
            gender=Person.Gender.MALE,
            birth_year=1900,
            biography="Người khai sáng dòng họ.\nCó nhiều đóng góp cho quê hương.",
            memorial_day=12,
            memorial_month=3,
            memorial_calendar=Person.CalendarType.LUNAR,
        )
        settings = ClanSettings.load()
        settings.root_person = root
        settings.save(update_fields=["root_person"])
        self.login()

        home_response = self.client.get(reverse("genealogy:home"))
        self.assertContains(
            home_response,
            f'<a class="action-tile" href="{reverse("genealogy:tree")}">',
        )

        tree_response = self.client.get(reverse("genealogy:tree"))
        self.assertEqual(tree_response.context["focus"], root)
        self.assertContains(tree_response, '<div class="app-shell tree-shell">')
        self.assertContains(tree_response, f'data-focus-id="{root.pk}"')
        self.assertContains(tree_response, f'data-root-id="{root.pk}"')
        self.assertContains(
            tree_response,
            f'id="treeBranchExportLink" class="secondary-button" '
            f'data-export-url="{reverse("genealogy:export_tree_png")}" '
            f'href="{reverse("genealogy:export_tree_png")}?focus={root.pk}" hidden',
        )
        self.assertContains(
            tree_response,
            '<p id="treeFocusLabel" class="secondary-text" aria-live="polite">'
            'Đang xem quanh <span id="treeFocusName">Nguyễn Văn Thủy Tổ</span>'
            "</p>",
            html=True,
        )
        self.assertContains(
            tree_response,
            '<section id="nearbyRelationships" class="focus-tree" '
            'aria-label="Quan hệ quanh Nguyễn Văn Thủy Tổ">',
        )
        response_html = tree_response.content.decode()
        self.assertLess(
            response_html.index('id="selectedBiography"'),
            response_html.index("Quan hệ gần"),
        )
        self.assertContains(tree_response, "Người khai sáng dòng họ.")
        root_chart_row = next(
            row for row in tree_response.context["chart_data"] if row["id"] == str(root.pk)
        )
        self.assertEqual(root_chart_row["data"]["biography"], root.biography)
        self.assertContains(tree_response, "1900/...")
        self.assertContains(tree_response, "Giỗ 12/3")
        self.assertNotContains(tree_response, "Giỗ 12/3 âm lịch")
        self.assertContains(
            tree_response,
            'data-font-regular-url="/static/fonts/Roboto-Regular.ttf"',
        )
        self.assertContains(
            tree_response,
            'data-font-medium-url="/static/fonts/Roboto-Medium.ttf"',
        )
        self.assertContains(
            tree_response,
            'data-font-bold-url="/static/fonts/Roboto-Bold.ttf"',
        )

        focused_response = self.client.get(
            reverse("genealogy:tree"),
            {"focus": self.father.pk},
        )
        self.assertEqual(focused_response.context["focus"], self.father)
        self.assertContains(
            focused_response,
            f'href="{reverse("genealogy:export_tree_png")}?focus={self.father.pk}">'
            "Tải ảnh nhánh này</a>",
        )

    def test_tree_generation_summary_includes_every_generation(self):
        root = Person.objects.create(full_name="Đời 1", is_clan_member=True)
        current = root
        for generation_number in range(2, 8):
            child = Person.objects.create(
                full_name=f"Đời {generation_number}",
                is_clan_member=True,
            )
            ParentChild.objects.create(parent=current, child=child)
            current = child
        settings = ClanSettings.load()
        settings.root_person = root
        settings.save(update_fields=["root_person"])
        self.login()

        response = self.client.get(reverse("genealogy:tree"))

        self.assertEqual(len(response.context["generations"]), 7)
        self.assertEqual(response.context["generations"][-1][0], current)
        self.assertContains(response, "<strong>Đời 7</strong>", html=True)

    def test_tree_script_updates_biography_when_a_card_is_selected(self):
        script_path = finders.find("js/family-tree.js")
        self.assertIsNotNone(script_path)
        with open(script_path, encoding="utf-8") as script_file:
            script = script_file.read()

        self.assertIn("function renderBiography(id)", script)
        self.assertIn("biographyText.textContent", script)
        self.assertIn("renderBiography(id);", script)

    def test_login_next_parameter_cannot_redirect_outside_application(self):
        response = self.client.post(
            reverse("genealogy:login") + "?next=https://example.invalid/steal",
            {"phone_number": "0912345678", "pin": "123456"},
        )
        self.assertRedirects(response, reverse("genealogy:home"))

    def test_viewer_cannot_open_admin_screen(self):
        self.login()
        response = self.client.get(reverse("genealogy:admin_family"))
        self.assertRedirects(response, reverse("genealogy:home"))

    def test_viewer_cannot_export_backup(self):
        self.login()
        response = self.client.get(reverse("genealogy:export_backup"))
        self.assertRedirects(response, reverse("genealogy:home"))

    def test_admin_can_export_backup_zip(self):
        self.login(phone="0987000000", pin="654321")
        response = self.client.get(reverse("genealogy:export_backup"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/zip")
        self.assertTrue(response.content.startswith(b"PK"))

    def test_admin_can_create_lock_and_reset_account_pin(self):
        self.login(phone="0987000000", pin="654321")
        response = self.client.post(
            reverse("genealogy:account_create"),
            {
                "phone_number": "0901 222 333",
                "first_name": "Bác An",
                "role": Account.Role.VIEWER,
                "linked_person": "",
                "pin": "112233",
                "pin_confirm": "112233",
            },
        )
        created = Account.objects.get(phone_number="+84901222333")
        self.assertRedirects(response, reverse("genealogy:account_list"))
        self.assertTrue(created.check_password("112233"))

        response = self.client.post(
            reverse("genealogy:account_reset_pin", args=[self.viewer.pk]),
            {"pin": "445566", "pin_confirm": "445566"},
        )
        self.assertRedirects(response, reverse("genealogy:account_list"))
        self.viewer.refresh_from_db()
        self.assertTrue(self.viewer.check_password("445566"))

        response = self.client.post(reverse("genealogy:account_toggle_active", args=[created.pk]))
        self.assertRedirects(response, reverse("genealogy:account_list"))
        created.refresh_from_db()
        self.assertFalse(created.is_active)

    def test_admin_cannot_lock_current_account(self):
        self.login(phone="0987000000", pin="654321")
        response = self.client.post(reverse("genealogy:account_toggle_active", args=[self.admin.pk]))
        self.assertRedirects(response, reverse("genealogy:account_list"))
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_admin_can_add_parent_spouse_and_choose_root(self):
        self.login(phone="0987000000", pin="654321")
        common = {"birth_year": "", "familiar_name": "", "confirm_duplicate": ""}
        self.client.post(
            reverse("genealogy:add_relative", args=[self.father.pk]),
            {**common, "relation_type": "parent", "full_name": "Nguyễn Văn Ông", "gender": Person.Gender.MALE},
        )
        parent = Person.objects.get(full_name="Nguyễn Văn Ông")
        self.assertTrue(ParentChild.objects.filter(parent=parent, child=self.father).exists())

        self.client.post(
            reverse("genealogy:add_relative", args=[self.father.pk]),
            {
                **common,
                "relation_type": "spouse",
                "full_name": "Trần Thị Vợ",
                "gender": Person.Gender.FEMALE,
                "wife_order": 2,
            },
        )
        spouse = Person.objects.get(full_name="Trần Thị Vợ")
        self.assertFalse(spouse.is_clan_member)
        self.assertTrue(
            Marriage.objects.filter(
                spouse_one=self.father,
                spouse_two=spouse,
                wife_order=2,
            ).exists()
        )

        response = self.client.post(reverse("genealogy:set_root_person", args=[parent.pk]))
        self.assertRedirects(response, reverse("genealogy:person_profile", args=[parent.pk]))
        self.assertEqual(ClanSettings.load().root_person, parent)

    def test_admin_can_link_two_existing_people_as_spouses(self):
        hung = Person.objects.create(full_name="Nguyễn Văn Hùng", gender=Person.Gender.MALE)
        thoa = Person.objects.create(
            full_name="Phạm Thị Thoa",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )
        child = Person.objects.create(full_name="Nguyễn Văn Con", gender=Person.Gender.MALE)
        ParentChild.objects.create(parent=hung, child=child)
        ParentChild.objects.create(parent=thoa, child=child)
        people_count = Person.objects.count()
        self.login(phone="0987000000", pin="654321")

        response = self.client.post(
            reverse("genealogy:link_existing_person", args=[hung.pk]),
            {"relation_type": "spouse", "related_person": thoa.pk},
        )

        self.assertRedirects(response, reverse("genealogy:person_profile", args=[hung.pk]))
        self.assertTrue(Marriage.objects.filter(spouse_one=hung, spouse_two=thoa).exists())
        self.assertEqual(Person.objects.count(), people_count)

        duplicate_response = self.client.post(
            reverse("genealogy:link_existing_person", args=[thoa.pk]),
            {"relation_type": "spouse", "related_person": hung.pk},
        )
        self.assertEqual(duplicate_response.status_code, 200)
        self.assertContains(duplicate_response, "lựa chọn hợp lệ")
        self.assertEqual(Marriage.objects.count(), 1)

    def test_link_existing_filters_spouse_candidates_by_gender_and_clan_membership(self):
        clan_candidate = Person.objects.create(
            full_name="Nguyễn Văn Người Trong Họ",
            gender=Person.Gender.MALE,
            is_clan_member=True,
        )
        outsider = Person.objects.create(
            full_name="Trần Thị Người Ngoài Họ",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )
        male_outsider = Person.objects.create(
            full_name="Trần Văn Người Ngoài Họ",
            gender=Person.Gender.MALE,
            is_clan_member=False,
        )
        self.login(phone="0987000000", pin="654321")

        response = self.client.get(
            reverse("genealogy:link_existing_person", args=[self.father.pk]),
            {"relation_type": "spouse"},
        )

        candidate_ids = set(
            response.context["form"].fields["related_person"].queryset.values_list(
                "pk", flat=True
            )
        )
        self.assertIn(outsider.pk, candidate_ids)
        self.assertNotIn(clan_candidate.pk, candidate_ids)
        self.assertNotIn(male_outsider.pk, candidate_ids)

    def test_link_existing_filters_parent_candidates_by_parent_type(self):
        child = Person.objects.create(
            full_name="Nguyễn Thị, húy Ngoan",
            gender=Person.Gender.FEMALE,
        )
        biological_father = Person.objects.create(
            full_name="Nguyễn Quý Công, tự húy Pháp Thông",
            gender=Person.Gender.MALE,
        )
        possible_adoptive_father = Person.objects.create(
            full_name="Nguyễn Văn Cha Nuôi",
            gender=Person.Gender.MALE,
        )
        fathers_wife = Person.objects.create(
            full_name="Nguyễn Thị, húy Hằng Tam",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )
        other_woman = Person.objects.create(
            full_name="Trần Thị Không Phải Vợ",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )
        Marriage.objects.create(
            spouse_one=biological_father,
            spouse_two=fathers_wife,
        )
        ParentChild.objects.create(parent=biological_father, child=child)
        self.login(phone="0987000000", pin="654321")
        url = reverse("genealogy:link_existing_person", args=[child.pk])

        biological_response = self.client.get(
            url,
            {
                "relation_type": "parent",
                "parent_child_type": ParentChild.RelationshipType.BIOLOGICAL,
            },
        )
        biological_ids = set(
            biological_response.context["form"]
            .fields["related_person"]
            .queryset.values_list("pk", flat=True)
        )
        self.assertNotIn(possible_adoptive_father.pk, biological_ids)
        self.assertIn(fathers_wife.pk, biological_ids)
        self.assertNotIn(other_woman.pk, biological_ids)

        adoptive_response = self.client.get(
            url,
            {
                "relation_type": "parent",
                "parent_child_type": ParentChild.RelationshipType.ADOPTIVE,
            },
        )
        adoptive_ids = set(
            adoptive_response.context["form"]
            .fields["related_person"]
            .queryset.values_list("pk", flat=True)
        )
        self.assertNotIn(possible_adoptive_father.pk, adoptive_ids)
        self.assertIn(fathers_wife.pk, adoptive_ids)
        self.assertIn(other_woman.pk, adoptive_ids)

        invalid_response = self.client.post(
            url,
            {
                "relation_type": "parent",
                "related_person": other_woman.pk,
                "parent_child_type": ParentChild.RelationshipType.BIOLOGICAL,
            },
        )
        self.assertEqual(invalid_response.status_code, 200)
        self.assertFalse(
            ParentChild.objects.filter(parent=other_woman, child=child).exists()
        )

        valid_response = self.client.post(
            url,
            {
                "relation_type": "parent",
                "related_person": fathers_wife.pk,
                "parent_child_type": ParentChild.RelationshipType.BIOLOGICAL,
            },
        )
        self.assertRedirects(
            valid_response,
            reverse("genealogy:person_profile", args=[child.pk]),
        )
        self.assertTrue(
            ParentChild.objects.filter(parent=fathers_wife, child=child).exists()
        )

    def test_adding_spouse_to_outsider_creates_clan_member(self):
        outsider = Person.objects.create(
            full_name="Trần Thị Người Ngoài",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )
        self.login(phone="0987000000", pin="654321")

        response = self.client.post(
            reverse("genealogy:add_relative", args=[outsider.pk]),
            {
                "relation_type": "spouse",
                "full_name": "Nguyễn Văn Người Trong Họ",
                "gender": Person.Gender.MALE,
                "wife_order": 1,
                "birth_year": "",
                "familiar_name": "",
                "parent_child_type": ParentChild.RelationshipType.BIOLOGICAL,
            },
        )

        spouse = Person.objects.get(full_name="Nguyễn Văn Người Trong Họ")
        self.assertRedirects(
            response,
            reverse("genealogy:person_profile", args=[spouse.pk]),
        )
        self.assertTrue(spouse.is_clan_member)
        self.assertTrue(
            Marriage.objects.filter(spouse_one=outsider, spouse_two=spouse).exists()
        )

    def test_missing_wife_order_uses_next_available_number(self):
        first_wife = Person.objects.create(
            full_name="Trần Thị Cả",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )
        Marriage.objects.create(
            spouse_one=self.father,
            spouse_two=first_wife,
            wife_order=1,
        )
        self.login(phone="0987000000", pin="654321")

        response = self.client.post(
            reverse("genealogy:add_relative", args=[self.father.pk]),
            {
                "relation_type": "spouse",
                "full_name": "Lê Thị Hai",
                "gender": Person.Gender.FEMALE,
                "birth_year": "",
                "familiar_name": "",
                "confirm_duplicate": "",
            },
        )

        second_wife = Person.objects.get(full_name="Lê Thị Hai")
        self.assertRedirects(
            response,
            reverse("genealogy:person_profile", args=[second_wife.pk]),
        )
        self.assertEqual(
            Marriage.objects.get(
                spouse_one=self.father,
                spouse_two=second_wife,
            ).wife_order,
            2,
        )

    def test_admin_can_edit_wife_order_from_profile(self):
        first_wife = Person.objects.create(
            full_name="Trần Thị Cả",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )
        second_wife = Person.objects.create(
            full_name="Lê Thị Hai",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )
        Marriage.objects.create(
            spouse_one=self.father,
            spouse_two=first_wife,
            wife_order=1,
        )
        second_marriage = Marriage.objects.create(
            spouse_one=second_wife,
            spouse_two=self.father,
            wife_order=2,
        )
        edit_url = reverse(
            "genealogy:edit_wife_order",
            args=[self.father.pk, second_marriage.pk],
        )
        self.login(phone="0987000000", pin="654321")

        profile_response = self.client.get(
            reverse("genealogy:person_profile", args=[self.father.pk])
        )
        self.assertContains(profile_response, "Vợ 2: Lê Thị Hai")
        self.assertContains(profile_response, edit_url)
        self.assertContains(profile_response, "Chỉnh thứ bậc")

        response = self.client.post(edit_url, {"wife_order": 3})

        self.assertRedirects(
            response,
            reverse("genealogy:person_profile", args=[self.father.pk]),
        )
        second_marriage.refresh_from_db()
        self.assertEqual(second_marriage.wife_order, 3)

        duplicate_response = self.client.post(edit_url, {"wife_order": 1})
        self.assertEqual(duplicate_response.status_code, 200)
        self.assertContains(duplicate_response, "đã có vợ ở thứ bậc này")
        second_marriage.refresh_from_db()
        self.assertEqual(second_marriage.wife_order, 3)

    def test_admin_can_edit_parent_child_relationship_from_profile(self):
        old_parent = Person.objects.create(full_name="Nguyễn Văn Cha Cũ", gender=Person.Gender.MALE)
        new_parent = Person.objects.create(full_name="Nguyễn Văn Cha Mới", gender=Person.Gender.MALE)
        child = Person.objects.create(full_name="Nguyễn Văn Con")
        relationship = ParentChild.objects.create(parent=old_parent, child=child)
        edit_url = reverse(
            "genealogy:edit_parent_child_relationship",
            args=[child.pk, relationship.pk],
        )
        self.login(phone="0987000000", pin="654321")

        profile_response = self.client.get(
            reverse("genealogy:person_profile", args=[child.pk])
        )
        self.assertContains(profile_response, edit_url)

        response = self.client.post(
            edit_url,
            {
                "parent": new_parent.pk,
                "child": child.pk,
                "relationship_type": ParentChild.RelationshipType.ADOPTIVE,
            },
        )

        self.assertRedirects(
            response,
            reverse("genealogy:person_profile", args=[child.pk]),
        )
        relationship.refresh_from_db()
        self.assertEqual(relationship.parent, new_parent)
        self.assertEqual(
            relationship.relationship_type,
            ParentChild.RelationshipType.ADOPTIVE,
        )

    def test_edit_parent_child_rejects_cycle_and_keeps_original_relationship(self):
        grandparent = Person.objects.create(full_name="Nguyễn Văn Ông")
        parent = Person.objects.create(full_name="Nguyễn Văn Cha")
        child = Person.objects.create(full_name="Nguyễn Văn Con")
        relationship = ParentChild.objects.create(parent=grandparent, child=parent)
        ParentChild.objects.create(parent=parent, child=child)
        self.login(phone="0987000000", pin="654321")

        response = self.client.post(
            reverse(
                "genealogy:edit_parent_child_relationship",
                args=[parent.pk, relationship.pk],
            ),
            {
                "parent": child.pk,
                "child": parent.pk,
                "relationship_type": ParentChild.RelationshipType.BIOLOGICAL,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "lựa chọn hợp lệ")
        relationship.refresh_from_db()
        self.assertEqual(relationship.parent, grandparent)
        self.assertEqual(relationship.child, parent)

    def test_edit_parent_child_rejects_a_third_parent(self):
        first_parent = Person.objects.create(
            full_name="Cha ruột",
            gender=Person.Gender.MALE,
        )
        second_parent = Person.objects.create(
            full_name="Cha nuôi",
            gender=Person.Gender.MALE,
        )
        old_parent = Person.objects.create(
            full_name="Cha của người khác",
            gender=Person.Gender.MALE,
        )
        child = Person.objects.create(full_name="Người đã có hai cha mẹ")
        other_child = Person.objects.create(full_name="Người con khác")
        ParentChild.objects.create(parent=first_parent, child=child)
        ParentChild.objects.create(
            parent=second_parent,
            child=child,
            relationship_type=ParentChild.RelationshipType.ADOPTIVE,
        )
        relationship = ParentChild.objects.create(parent=old_parent, child=other_child)
        self.login(phone="0987000000", pin="654321")

        response = self.client.post(
            reverse(
                "genealogy:edit_parent_child_relationship",
                args=[old_parent.pk, relationship.pk],
            ),
            {
                "parent": old_parent.pk,
                "child": child.pk,
                "relationship_type": ParentChild.RelationshipType.BIOLOGICAL,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "lựa chọn hợp lệ")
        relationship.refresh_from_db()
        self.assertEqual(relationship.child, other_child)

    def test_admin_can_remove_parent_child_relationship_without_deleting_people(self):
        parent = Person.objects.create(full_name="Nguyễn Văn Cha")
        child = Person.objects.create(full_name="Nguyễn Văn Con")
        relationship = ParentChild.objects.create(parent=parent, child=child)
        people_count = Person.objects.count()
        delete_url = reverse(
            "genealogy:delete_parent_child_relationship",
            args=[child.pk, relationship.pk],
        )
        self.login(phone="0987000000", pin="654321")

        confirm_response = self.client.get(delete_url)
        self.assertContains(confirm_response, "Hồ sơ của cả hai người vẫn được giữ nguyên")
        response = self.client.post(delete_url)

        self.assertRedirects(
            response,
            reverse("genealogy:person_profile", args=[child.pk]),
        )
        self.assertFalse(ParentChild.objects.filter(pk=relationship.pk).exists())
        self.assertEqual(Person.objects.count(), people_count)

    def test_admin_can_edit_and_remove_marriage_relationship(self):
        first_spouse = Person.objects.create(
            full_name="Trần Thị Cũ",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )
        new_spouse = Person.objects.create(
            full_name="Lê Thị Mới",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )
        marriage = Marriage.objects.create(
            spouse_one=self.father,
            spouse_two=first_spouse,
        )
        edit_url = reverse(
            "genealogy:edit_marriage_relationship",
            args=[self.father.pk, marriage.pk],
        )
        self.login(phone="0987000000", pin="654321")

        response = self.client.post(
            edit_url,
            {
                "spouse_one": self.father.pk,
                "spouse_two": new_spouse.pk,
                "start_year": 1980,
                "end_year": 2000,
                "wife_order": 2,
            },
        )

        self.assertRedirects(
            response,
            reverse("genealogy:person_profile", args=[self.father.pk]),
        )
        marriage.refresh_from_db()
        self.assertEqual(marriage.spouse_two, new_spouse)
        self.assertEqual((marriage.start_year, marriage.end_year, marriage.wife_order), (1980, 2000, 2))

        people_count = Person.objects.count()
        delete_url = reverse(
            "genealogy:delete_marriage_relationship",
            args=[self.father.pk, marriage.pk],
        )
        self.client.post(delete_url)
        self.assertFalse(Marriage.objects.filter(pk=marriage.pk).exists())
        self.assertEqual(Person.objects.count(), people_count)

    def test_edit_marriage_rejects_end_year_before_start_year(self):
        spouse = Person.objects.create(
            full_name="Trần Thị Vợ",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )
        marriage = Marriage.objects.create(spouse_one=self.father, spouse_two=spouse)
        self.login(phone="0987000000", pin="654321")

        response = self.client.post(
            reverse(
                "genealogy:edit_marriage_relationship",
                args=[self.father.pk, marriage.pk],
            ),
            {
                "spouse_one": self.father.pk,
                "spouse_two": spouse.pk,
                "start_year": 2000,
                "end_year": 1999,
                "wife_order": 1,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Năm kết thúc không được nhỏ hơn năm bắt đầu")
        marriage.refresh_from_db()
        self.assertIsNone(marriage.start_year)

    def test_admin_can_convert_parent_child_to_marriage_atomically(self):
        wife = Person.objects.create(
            full_name="Trần Thị Người Hai",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )
        relationship = ParentChild.objects.create(parent=self.father, child=wife)
        self.login(phone="0987000000", pin="654321")

        response = self.client.post(
            reverse(
                "genealogy:convert_parent_child_to_marriage",
                args=[self.father.pk, relationship.pk],
            ),
            {
                "start_year": 1975,
                "end_year": "",
                "wife_order": 1,
                "outside_person": wife.pk,
                "confirm_change": "on",
            },
        )

        self.assertRedirects(
            response,
            reverse("genealogy:person_profile", args=[self.father.pk]),
        )
        self.assertFalse(ParentChild.objects.filter(pk=relationship.pk).exists())
        marriage = Marriage.objects.get(spouse_one=self.father, spouse_two=wife)
        self.assertEqual(marriage.start_year, 1975)

    def test_admin_can_convert_marriage_to_parent_child_with_direction(self):
        child = Person.objects.create(
            full_name="Nguyễn Văn Người Hai",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )
        marriage = Marriage.objects.create(spouse_one=self.father, spouse_two=child)
        self.login(phone="0987000000", pin="654321")

        response = self.client.post(
            reverse(
                "genealogy:convert_marriage_to_parent_child",
                args=[self.father.pk, marriage.pk],
            ),
            {
                "parent": self.father.pk,
                "relationship_type": ParentChild.RelationshipType.ADOPTIVE,
                "confirm_change": "on",
            },
        )

        self.assertRedirects(
            response,
            reverse("genealogy:person_profile", args=[self.father.pk]),
        )
        self.assertFalse(Marriage.objects.filter(pk=marriage.pk).exists())
        relationship = ParentChild.objects.get(parent=self.father, child=child)
        self.assertEqual(
            relationship.relationship_type,
            ParentChild.RelationshipType.ADOPTIVE,
        )
        child.refresh_from_db()
        self.assertTrue(child.is_clan_member)

    def test_viewer_cannot_edit_or_delete_relationships(self):
        child = Person.objects.create(full_name="Nguyễn Văn Con")
        relationship = ParentChild.objects.create(parent=self.father, child=child)
        self.login()

        for url_name in (
            "edit_parent_child_relationship",
            "delete_parent_child_relationship",
            "convert_parent_child_to_marriage",
        ):
            response = self.client.get(
                reverse(f"genealogy:{url_name}", args=[self.father.pk, relationship.pk])
            )
            self.assertRedirects(response, reverse("genealogy:home"))

    def test_profile_hides_wife_rank_when_husband_has_only_one_wife(self):
        wife = Person.objects.create(
            full_name="Trần Thị Duy Nhất",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )
        Marriage.objects.create(
            spouse_one=self.father,
            spouse_two=wife,
            wife_order=1,
        )
        self.login(phone="0987000000", pin="654321")

        husband_profile = self.client.get(
            reverse("genealogy:person_profile", args=[self.father.pk])
        )
        wife_profile = self.client.get(
            reverse("genealogy:person_profile", args=[wife.pk])
        )

        self.assertNotContains(husband_profile, "Vợ cả")
        self.assertNotContains(wife_profile, "Vợ cả")

    def test_admin_can_link_existing_parent_and_child(self):
        parent = Person.objects.create(full_name="Nguyễn Văn Ông", gender=Person.Gender.MALE)
        child = Person.objects.create(full_name="Nguyễn Văn Con", gender=Person.Gender.MALE)
        self.login(phone="0987000000", pin="654321")

        parent_response = self.client.post(
            reverse("genealogy:link_existing_person", args=[self.father.pk]),
            {"relation_type": "parent", "related_person": parent.pk},
        )
        self.assertRedirects(
            parent_response,
            reverse("genealogy:person_profile", args=[self.father.pk]),
        )
        self.assertTrue(ParentChild.objects.filter(parent=parent, child=self.father).exists())

        child_response = self.client.post(
            reverse("genealogy:link_existing_person", args=[self.father.pk]),
            {"relation_type": "child", "related_person": child.pk},
        )
        self.assertRedirects(
            child_response,
            reverse("genealogy:person_profile", args=[self.father.pk]),
        )
        self.assertTrue(ParentChild.objects.filter(parent=self.father, child=child).exists())

    def test_relationship_forms_do_not_offer_explicit_sibling_links(self):
        self.login(phone="0987000000", pin="654321")

        add_response = self.client.get(
            reverse("genealogy:add_relative", args=[self.father.pk])
        )
        link_response = self.client.get(
            reverse("genealogy:link_existing_person", args=[self.father.pk])
        )

        self.assertNotIn(
            "sibling",
            dict(add_response.context["form"].fields["relation_type"].choices),
        )
        self.assertNotIn(
            "sibling",
            dict(link_response.context["form"].fields["relation_type"].choices),
        )

    def test_link_existing_person_is_admin_only_and_excludes_current_person(self):
        other = Person.objects.create(full_name="Nguyễn Văn Khác")
        self.login()
        denied_response = self.client.get(
            reverse("genealogy:link_existing_person", args=[self.father.pk])
        )
        self.assertRedirects(denied_response, reverse("genealogy:home"))

        self.client.logout()
        self.login(phone="0987000000", pin="654321")
        response = self.client.get(
            reverse("genealogy:link_existing_person", args=[self.father.pk])
        )
        queryset = response.context["form"].fields["related_person"].queryset
        self.assertNotIn(self.father, queryset)
        self.assertIn(other, queryset)

    def test_root_selection_button_is_disabled_only_for_current_root(self):
        settings = ClanSettings.load()
        settings.root_person = self.father
        settings.save(update_fields=["root_person"])
        other_member = Person.objects.create(
            full_name="Nguyễn Văn Thành Viên",
            gender=Person.Gender.MALE,
        )
        self.login(phone="0987000000", pin="654321")

        response = self.client.get(
            reverse("genealogy:person_profile", args=[self.father.pk])
        )
        self.assertTrue(response.context["is_root_person"])
        self.assertContains(
            response,
            '<button class="secondary-button" type="submit" disabled '
            'aria-disabled="true" title="Người này đang là thủy tổ">'
            "Chọn làm thủy tổ</button>",
            html=True,
        )

        response = self.client.get(
            reverse("genealogy:person_profile", args=[other_member.pk])
        )
        self.assertFalse(response.context["is_root_person"])
        self.assertContains(
            response,
            '<button class="secondary-button" type="submit">'
            "Chọn làm thủy tổ</button>",
            html=True,
        )

        daughter = Person.objects.create(
            full_name="Nguyễn Thị Con Gái",
            gender=Person.Gender.FEMALE,
            is_clan_member=True,
        )
        response = self.client.get(
            reverse("genealogy:person_profile", args=[daughter.pk])
        )
        self.assertNotContains(response, "Chọn làm thủy tổ")

        response = self.client.post(
            reverse("genealogy:set_root_person", args=[daughter.pk])
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(ClanSettings.load().root_person, self.father)

    def test_member_can_export_tree_as_valid_png(self):
        settings = ClanSettings.load()
        settings.root_person = self.father
        settings.save()
        self.login()
        response = self.client.get(reverse("genealogy:export_tree_png"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")
        image = Image.open(io.BytesIO(response.content))
        self.assertEqual(image.format, "PNG")
        self.assertGreaterEqual(image.width, 1200)
        self.assertGreaterEqual(image.height, 400)

    def test_member_can_export_browser_rendered_tree_as_valid_pdf(self):
        self.login()
        source = io.BytesIO()
        Image.new("RGBA", (640, 360), (0, 0, 0, 0)).save(source, format="PNG")

        response = self.client.post(
            reverse("genealogy:export_tree_pdf"),
            {
                "tree_image": SimpleUploadedFile(
                    "tree.png", source.getvalue(), content_type="image/png"
                ),
                "focus": str(self.father.pk),
                "render_dpi": "288",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(response.content.startswith(b"%PDF"))
        self.assertIn(b"/FlateDecode", response.content)
        self.assertNotIn(b"/DCTDecode", response.content)
        self.assertIn(b"/Interpolate false", response.content)
        self.assertIn(str(self.father.pk)[:8], response["Content-Disposition"])

    def test_tree_pdf_export_normalizes_low_dpi_from_large_branch(self):
        self.login()
        source = io.BytesIO()
        Image.new("RGB", (640, 360), "white").save(source, format="PNG")

        response = self.client.post(
            reverse("genealogy:export_tree_pdf"),
            {
                "tree_image": SimpleUploadedFile(
                    "large-branch.png", source.getvalue(), content_type="image/png"
                ),
                "render_dpi": "36",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.content.startswith(b"%PDF"))
        self.assertIn(b"/MediaBox [0 0 640 360]", response.content)

    def test_pdf_export_fonts_are_packaged(self):
        for filename in (
            "fonts/Roboto-Regular.ttf",
            "fonts/Roboto-Medium.ttf",
            "fonts/Roboto-Bold.ttf",
            "fonts/LICENSE-Roboto.txt",
        ):
            with self.subTest(filename=filename):
                self.assertIsNotNone(finders.find(filename))

    def test_tree_pdf_snapshot_normalizes_svg_dimensions_for_mobile(self):
        script_path = finders.find("js/family-tree.js")
        self.assertIsNotNone(script_path)
        with open(script_path, encoding="utf-8") as script_file:
            script = script_file.read()

        self.assertIn(
            'clone.setAttribute("preserveAspectRatio","xMinYMin meet")', script
        )
        self.assertIn(
            'clone.style.setProperty("width",rasterWidth+"px","important")', script
        )
        self.assertIn(
            'clone.style.setProperty("height",rasterHeight+"px","important")', script
        )
        self.assertIn("dpi:Math.max(72,72*scale)", script)

    def test_tree_pdf_export_waits_for_stable_layout_and_uses_white_background(self):
        script_path = finders.find("js/family-tree.js")
        self.assertIsNotNone(script_path)
        with open(script_path, encoding="utf-8") as script_file:
            script = script_file.read()

        self.assertIn("function waitForStableTreeLayout()", script)
        self.assertIn("stableFrames>=3", script)
        self.assertIn("return waitForStableTreeLayout().then", script)
        self.assertIn('clone.style.background="#FFFFFF"', script)
        self.assertIn('context.fillStyle="#FFFFFF"', script)
        self.assertIn('context.imageSmoothingQuality="high"', script)

    def test_tree_pdf_export_rejects_missing_or_non_png_snapshot(self):
        self.login()
        missing = self.client.post(reverse("genealogy:export_tree_pdf"))
        invalid = self.client.post(
            reverse("genealogy:export_tree_pdf"),
            {
                "tree_image": SimpleUploadedFile(
                    "tree.txt", b"not-a-png", content_type="text/plain"
                )
            },
        )

        self.assertEqual(missing.status_code, 400)
        self.assertEqual(invalid.status_code, 400)

    def test_admin_can_add_child(self):
        self.login(phone="0987000000", pin="654321")
        response = self.client.post(
            reverse("genealogy:add_child_for_person", args=[self.father.pk]),
            {
                "full_name": "Nguyễn Văn Nam",
                "birth_year": 1985,
                "gender": Person.Gender.MALE,
                "father": self.father.pk,
                "mother": "",
            },
        )
        child = Person.objects.get(full_name="Nguyễn Văn Nam")
        self.assertRedirects(response, reverse("genealogy:person_profile", args=[child.pk]))
        self.assertTrue(ParentChild.objects.filter(parent=self.father, child=child).exists())

    def test_adoptive_child_is_saved_and_labeled_on_profiles_and_tree(self):
        settings = ClanSettings.load()
        settings.root_person = self.father
        settings.save(update_fields=["root_person"])
        self.login(phone="0987000000", pin="654321")

        response = self.client.post(
            reverse("genealogy:add_child_for_person", args=[self.father.pk]),
            {
                "full_name": "Nguyễn Văn Con Nuôi",
                "birth_year": 1995,
                "gender": Person.Gender.MALE,
                "father": self.father.pk,
                "mother": "",
                "relationship_type": ParentChild.RelationshipType.ADOPTIVE,
            },
        )

        child = Person.objects.get(full_name="Nguyễn Văn Con Nuôi")
        self.assertRedirects(response, reverse("genealogy:person_profile", args=[child.pk]))
        link = ParentChild.objects.get(parent=self.father, child=child)
        self.assertEqual(link.relationship_type, ParentChild.RelationshipType.ADOPTIVE)

        child_profile = self.client.get(reverse("genealogy:person_profile", args=[child.pk]))
        father_profile = self.client.get(reverse("genealogy:person_profile", args=[self.father.pk]))
        self.assertContains(child_profile, "Cha nuôi")
        self.assertContains(father_profile, "Con nuôi")

        tree_response = self.client.get(reverse("genealogy:tree"), {"focus": child.pk})
        child_row = next(
            row for row in tree_response.context["chart_data"] if row["id"] == str(child.pk)
        )
        self.assertTrue(child_row["data"]["adopted"])
        self.assertTrue(tree_response.context["has_adoptive_relationships"])
        self.assertContains(tree_response, "Đường nét đứt biểu thị quan hệ nhận nuôi.")

        export_response = self.client.get(reverse("genealogy:export_tree_png"))
        self.assertEqual(export_response.status_code, 200)
        self.assertEqual(export_response["Content-Type"], "image/png")
        self.assertEqual(Image.open(io.BytesIO(export_response.content)).format, "PNG")

    def test_admin_can_link_existing_person_as_adoptive_child(self):
        child = Person.objects.create(full_name="Nguyễn Văn Đã Có")
        self.login(phone="0987000000", pin="654321")

        response = self.client.post(
            reverse("genealogy:link_existing_person", args=[self.father.pk]),
            {
                "relation_type": "child",
                "related_person": child.pk,
                "parent_child_type": ParentChild.RelationshipType.ADOPTIVE,
            },
        )

        self.assertRedirects(
            response,
            reverse("genealogy:person_profile", args=[self.father.pk]),
        )
        self.assertEqual(
            ParentChild.objects.get(parent=self.father, child=child).relationship_type,
            ParentChild.RelationshipType.ADOPTIVE,
        )

    def test_admin_cannot_add_children_for_daughter_or_son_in_law(self):
        daughter = Person.objects.create(
            full_name="Nguyễn Thị Con Gái",
            gender=Person.Gender.FEMALE,
            is_clan_member=True,
        )
        son_in_law = Person.objects.create(
            full_name="Trần Văn Con Rể",
            gender=Person.Gender.MALE,
            is_clan_member=False,
        )
        Marriage.objects.create(spouse_one=daughter, spouse_two=son_in_law)
        self.login(phone="0987000000", pin="654321")

        for person in (daughter, son_in_law):
            profile_response = self.client.get(
                reverse("genealogy:person_profile", args=[person.pk])
            )
            self.assertNotContains(
                profile_response,
                reverse("genealogy:add_child_for_person", args=[person.pk]),
            )

            add_response = self.client.post(
                reverse("genealogy:add_child_for_person", args=[person.pk]),
                {
                    "full_name": f"Con của {person.full_name}",
                    "birth_year": 2000,
                    "gender": Person.Gender.MALE,
                    "father": son_in_law.pk,
                    "mother": daughter.pk,
                },
            )
            self.assertEqual(add_response.status_code, 404)

            link_response = self.client.get(
                reverse("genealogy:link_existing_person", args=[person.pk])
            )
            relation_choices = dict(
                link_response.context["form"].fields["relation_type"].choices
            )
            self.assertNotIn("child", relation_choices)

        self.assertFalse(Person.objects.filter(full_name__startswith="Con của").exists())

    def test_global_add_child_excludes_daughter_and_son_in_law_as_parents(self):
        daughter = Person.objects.create(
            full_name="Nguyễn Thị Con Gái",
            gender=Person.Gender.FEMALE,
            is_clan_member=True,
        )
        son_in_law = Person.objects.create(
            full_name="Trần Văn Con Rể",
            gender=Person.Gender.MALE,
            is_clan_member=False,
        )
        daughter_in_law = Person.objects.create(
            full_name="Lê Thị Con Dâu",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )
        self.login(phone="0987000000", pin="654321")

        response = self.client.get(reverse("genealogy:add_child"))

        father_queryset = response.context["form"].fields["father"].queryset
        mother_queryset = response.context["form"].fields["mother"].queryset
        self.assertIn(self.father, father_queryset)
        self.assertNotIn(son_in_law, father_queryset)
        self.assertIn(daughter_in_law, mother_queryset)
        self.assertNotIn(daughter, mother_queryset)

    def test_add_child_only_lists_and_accepts_fathers_wives_as_mother(self):
        wife = Person.objects.create(
            full_name="Trần Thị Vợ",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )
        other_woman = Person.objects.create(full_name="Lê Thị Khác", gender=Person.Gender.FEMALE)
        Marriage.objects.create(spouse_one=wife, spouse_two=self.father)
        self.login(phone="0987000000", pin="654321")

        response = self.client.get(
            reverse("genealogy:add_child_for_person", args=[self.father.pk])
        )
        mother_queryset = response.context["form"].fields["mother"].queryset
        self.assertQuerySetEqual(mother_queryset, [wife])

        response = self.client.post(
            reverse("genealogy:add_child_for_person", args=[self.father.pk]),
            {
                "full_name": "Nguyễn Văn Không Hợp Lệ",
                "birth_year": 1985,
                "gender": Person.Gender.MALE,
                "father": self.father.pk,
                "mother": other_woman.pk,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors["mother"])
        self.assertFalse(Person.objects.filter(full_name="Nguyễn Văn Không Hợp Lệ").exists())

        response = self.client.post(
            reverse("genealogy:add_child_for_person", args=[self.father.pk]),
            {
                "full_name": "Nguyễn Văn Hợp Lệ",
                "birth_year": 1985,
                "gender": Person.Gender.MALE,
                "father": self.father.pk,
                "mother": wife.pk,
            },
        )
        child = Person.objects.get(full_name="Nguyễn Văn Hợp Lệ")
        self.assertRedirects(response, reverse("genealogy:person_profile", args=[child.pk]))
        self.assertTrue(ParentChild.objects.filter(parent=wife, child=child).exists())

    def test_add_child_for_wife_only_lists_and_accepts_her_husbands_as_father(self):
        wife = Person.objects.create(
            full_name="Phạm Thị Thoa",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )
        other_man = Person.objects.create(
            full_name="Nguyễn Văn Không Phải Chồng",
            gender=Person.Gender.MALE,
        )
        Marriage.objects.create(spouse_one=wife, spouse_two=self.father)
        self.login(phone="0987000000", pin="654321")

        url = reverse("genealogy:add_child_for_person", args=[wife.pk])
        response = self.client.get(url)

        father_queryset = response.context["form"].fields["father"].queryset
        self.assertQuerySetEqual(father_queryset, [self.father])

        response = self.client.post(
            url,
            {
                "full_name": "Nguyễn Văn Không Hợp Lệ",
                "birth_year": 1985,
                "gender": Person.Gender.MALE,
                "father": other_man.pk,
                "mother": wife.pk,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors["father"])
        self.assertFalse(Person.objects.filter(full_name="Nguyễn Văn Không Hợp Lệ").exists())

        response = self.client.post(
            url,
            {
                "full_name": "Nguyễn Văn Hợp Lệ Từ Mẹ",
                "birth_year": 1985,
                "gender": Person.Gender.MALE,
                "father": self.father.pk,
                "mother": wife.pk,
            },
        )
        child = Person.objects.get(full_name="Nguyễn Văn Hợp Lệ Từ Mẹ")
        self.assertRedirects(response, reverse("genealogy:person_profile", args=[child.pk]))
        self.assertTrue(ParentChild.objects.filter(parent=self.father, child=child).exists())
        self.assertTrue(ParentChild.objects.filter(parent=wife, child=child).exists())

    def test_admin_can_create_first_person_without_existing_parent(self):
        self.login(phone="0987000000", pin="654321")
        response = self.client.post(
            reverse("genealogy:create_person"),
            {
                "full_name": "Nguyễn Văn Thủy Tổ",
                "gender": Person.Gender.MALE,
                "memorial_calendar": Person.CalendarType.LUNAR,
                "is_clan_member": "on",
            },
        )
        person = Person.objects.get(full_name="Nguyễn Văn Thủy Tổ")
        self.assertRedirects(response, reverse("genealogy:person_profile", args=[person.pk]))
        self.assertEqual(ClanSettings.load().root_person, person)

    def test_three_failed_logins_lock_account(self):
        for _ in range(3):
            response = self.client.post(
                reverse("genealogy:login"), {"phone_number": "0912345678", "pin": "000000"}
            )
        self.viewer.refresh_from_db()
        self.assertTrue(self.viewer.is_temporarily_locked)
        self.assertContains(response, "tạm khóa")

    def test_viewer_cannot_edit_person_by_direct_request(self):
        self.login()
        response = self.client.post(
            reverse("genealogy:edit_person", args=[self.father.pk]),
            {"full_name": "Tên bị sửa", "gender": Person.Gender.MALE},
        )
        self.assertRedirects(response, reverse("genealogy:home"))
        self.father.refresh_from_db()
        self.assertEqual(self.father.full_name, "Nguyễn Văn Minh")

    def test_admin_can_edit_delete_and_restore_person(self):
        self.login(phone="0987000000", pin="654321")
        response = self.client.post(
            reverse("genealogy:edit_person", args=[self.father.pk]),
            {
                "full_name": "Nguyễn Văn Minh Mới",
                "gender": Person.Gender.MALE,
                "memorial_calendar": Person.CalendarType.LUNAR,
                "is_clan_member": "on",
            },
        )
        self.assertRedirects(response, reverse("genealogy:person_profile", args=[self.father.pk]))
        self.father.refresh_from_db()
        self.assertEqual(self.father.full_name, "Nguyễn Văn Minh Mới")

        response = self.client.post(reverse("genealogy:delete_person", args=[self.father.pk]))
        self.assertRedirects(response, reverse("genealogy:admin_family"))
        self.father.refresh_from_db()
        self.assertIsNotNone(self.father.deleted_at)

        response = self.client.post(reverse("genealogy:restore_person", args=[self.father.pk]))
        self.assertRedirects(response, reverse("genealogy:admin_family"))
        self.father.refresh_from_db()
        self.assertIsNone(self.father.deleted_at)
