from django.core.exceptions import ValidationError
from django.test import TestCase

from genealogy.constants import MAX_PEOPLE
from genealogy.forms import PersonForm
from genealogy.managers import normalize_vietnamese_phone
from genealogy.models import Marriage, ParentChild, Person
from genealogy.services.tree import family_chart_data


class PhoneNormalizationTests(TestCase):
    def test_normalizes_local_vietnamese_number(self):
        self.assertEqual(normalize_vietnamese_phone("0912 345 678"), "+84912345678")

    def test_rejects_invalid_number(self):
        with self.assertRaises(ValueError):
            normalize_vietnamese_phone("123")


class RelationshipValidationTests(TestCase):
    def setUp(self):
        self.grandparent = Person.objects.create(
            full_name="Nguyễn Văn A", gender=Person.Gender.MALE
        )
        self.parent = Person.objects.create(
            full_name="Nguyễn Văn B", gender=Person.Gender.MALE
        )
        self.child = Person.objects.create(
            full_name="Nguyễn Văn C", gender=Person.Gender.MALE
        )
        ParentChild.objects.create(parent=self.grandparent, child=self.parent)
        ParentChild.objects.create(parent=self.parent, child=self.child)

    def test_rejects_ancestry_cycle(self):
        relation = ParentChild(parent=self.child, child=self.grandparent)
        with self.assertRaises(ValidationError):
            relation.save()

    def test_rejects_self_parent(self):
        relation = ParentChild(parent=self.parent, child=self.parent)
        with self.assertRaises(ValidationError):
            relation.save()

    def test_child_of_clan_father_is_promoted_to_clan_member(self):
        father = Person.objects.create(
            full_name="Nguyễn Văn Cha",
            gender=Person.Gender.MALE,
            is_clan_member=True,
        )
        former_spouse = Person.objects.create(
            full_name="Nguyễn Thị Con",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )

        ParentChild.objects.create(parent=father, child=former_spouse)

        former_spouse.refresh_from_db()
        self.assertTrue(former_spouse.is_clan_member)

    def test_child_of_non_clan_parent_is_not_promoted(self):
        outside_parent = Person.objects.create(
            full_name="Người ngoài họ",
            gender=Person.Gender.MALE,
            is_clan_member=False,
        )
        child = Person.objects.create(
            full_name="Người con ngoài họ",
            is_clan_member=False,
        )

        ParentChild.objects.create(parent=outside_parent, child=child)

        child.refresh_from_db()
        self.assertFalse(child.is_clan_member)

    def test_allows_one_biological_and_one_adoptive_father(self):
        child = Person.objects.create(full_name="Người con")
        biological_father = Person.objects.create(
            full_name="Cha ruột",
            gender=Person.Gender.MALE,
        )
        adoptive_father = Person.objects.create(
            full_name="Cha nuôi",
            gender=Person.Gender.MALE,
        )

        ParentChild.objects.create(parent=biological_father, child=child)
        ParentChild.objects.create(
            parent=adoptive_father,
            child=child,
            relationship_type=ParentChild.RelationshipType.ADOPTIVE,
        )

        self.assertEqual(child.parent_links.count(), 2)

    def test_rejects_two_biological_fathers(self):
        child = Person.objects.create(full_name="Người con")
        first_father = Person.objects.create(full_name="Cha thứ nhất", gender=Person.Gender.MALE)
        second_father = Person.objects.create(full_name="Cha thứ hai", gender=Person.Gender.MALE)
        ParentChild.objects.create(parent=first_father, child=child)

        with self.assertRaisesMessage(ValidationError, "một cha ruột"):
            ParentChild.objects.create(parent=second_father, child=child)

    def test_rejects_two_adoptive_mothers(self):
        child = Person.objects.create(full_name="Người con")
        first_mother = Person.objects.create(
            full_name="Mẹ nuôi thứ nhất",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )
        second_mother = Person.objects.create(
            full_name="Mẹ nuôi thứ hai",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )
        ParentChild.objects.create(
            parent=first_mother,
            child=child,
            relationship_type=ParentChild.RelationshipType.ADOPTIVE,
        )

        with self.assertRaisesMessage(ValidationError, "một mẹ nuôi"):
            ParentChild.objects.create(
                parent=second_mother,
                child=child,
                relationship_type=ParentChild.RelationshipType.ADOPTIVE,
            )

    def test_marriage_requires_exactly_one_clan_member(self):
        clan_person = Person.objects.create(
            full_name="Người trong họ",
            gender=Person.Gender.MALE,
            is_clan_member=True,
        )
        another_clan_person = Person.objects.create(
            full_name="Người cũng trong họ",
            gender=Person.Gender.FEMALE,
            is_clan_member=True,
        )
        outsider = Person.objects.create(
            full_name="Người ngoài họ",
            gender=Person.Gender.FEMALE,
            is_clan_member=False,
        )
        another_outsider = Person.objects.create(
            full_name="Người ngoài họ khác",
            gender=Person.Gender.MALE,
            is_clan_member=False,
        )

        with self.assertRaisesMessage(ValidationError, "đúng một người thuộc dòng họ"):
            Marriage.objects.create(
                spouse_one=clan_person,
                spouse_two=another_clan_person,
            )
        with self.assertRaisesMessage(ValidationError, "đúng một người thuộc dòng họ"):
            Marriage.objects.create(
                spouse_one=outsider,
                spouse_two=another_outsider,
            )

        marriage = Marriage.objects.create(spouse_one=clan_person, spouse_two=outsider)
        self.assertIsNotNone(marriage.pk)

    def test_marriage_requires_one_man_and_one_woman(self):
        clan_man = Person.objects.create(
            full_name="Người nam trong họ",
            gender=Person.Gender.MALE,
            is_clan_member=True,
        )
        outside_man = Person.objects.create(
            full_name="Người nam ngoài họ",
            gender=Person.Gender.MALE,
            is_clan_member=False,
        )

        with self.assertRaisesMessage(ValidationError, "một người nam và một người nữ"):
            Marriage.objects.create(spouse_one=clan_man, spouse_two=outside_man)

    def test_family_chart_includes_spouse_but_not_spouse_family(self):
        spouse = Person.objects.create(full_name="Trần Thị D", gender=Person.Gender.FEMALE, is_clan_member=False)
        spouse_parent = Person.objects.create(full_name="Trần Văn E", is_clan_member=False)
        Marriage.objects.create(spouse_one=self.child, spouse_two=spouse)
        ParentChild.objects.create(parent=spouse_parent, child=spouse)

        chart = family_chart_data(self.grandparent)
        ids = {row["id"] for row in chart}
        self.assertIn(str(spouse.pk), ids)
        self.assertNotIn(str(spouse_parent.pk), ids)
        child_row = next(row for row in chart if row["id"] == str(self.child.pk))
        self.assertIn(str(spouse.pk), child_row["rels"]["spouses"])
        spouse_row = next(row for row in chart if row["id"] == str(spouse.pk))
        self.assertEqual(spouse_row["data"]["wife label"], "")

    def test_rejects_duplicate_wife_order_for_same_husband(self):
        husband = Person.objects.create(full_name="Nguyễn Văn Chồng", gender=Person.Gender.MALE)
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
            spouse_one=husband,
            spouse_two=first_wife,
            wife_order=1,
        )

        with self.assertRaises(ValidationError):
            Marriage.objects.create(
                spouse_one=second_wife,
                spouse_two=husband,
                wife_order=1,
            )


class FamilyChartCapacityTests(TestCase):
    def test_lifespan_uses_birth_and_death_year_placeholders(self):
        cases = (
            ({"birth_year": 1900, "death_year": 1980}, "1900/1980"),
            ({"birth_year": 1900}, "1900/..."),
            ({"death_year": 1980}, ".../1980"),
            ({}, ".../..."),
        )

        for years, expected in cases:
            with self.subTest(years=years):
                person = Person(full_name="Thành viên", **years)
                self.assertEqual(person.lifespan, expected)

    def test_person_form_allows_499_people_but_rejects_the_501st(self):
        Person.objects.bulk_create(
            [Person(full_name=f"Thành viên {index:03d}") for index in range(MAX_PEOPLE - 1)]
        )
        form_data = {
            "full_name": "Người thứ 500",
            "gender": Person.Gender.UNKNOWN,
            "memorial_calendar": Person.CalendarType.LUNAR,
        }
        form = PersonForm(data=form_data)
        self.assertTrue(form.is_valid(), form.errors)

        Person.objects.create(full_name="Người thứ 500")
        form = PersonForm(data={**form_data, "full_name": "Người thứ 501"})
        self.assertFalse(form.is_valid())
        self.assertIn(f"giới hạn {MAX_PEOPLE} người", form.non_field_errors()[0])

    def test_memorial_date_is_serialized_for_tree_cards(self):
        root = Person.objects.create(
            full_name="Thủy tổ",
            memorial_day=12,
            memorial_month=3,
            memorial_calendar=Person.CalendarType.LUNAR,
            memorial_is_leap_month=True,
        )

        chart = family_chart_data(root)

        self.assertEqual(
            chart[0]["data"]["memorial date"],
            "Giỗ 12/3 (tháng nhuận)",
        )

    def test_tree_memorial_date_is_empty_when_not_recorded(self):
        root = Person.objects.create(full_name="Thủy tổ")

        chart = family_chart_data(root)

        self.assertEqual(chart[0]["data"]["memorial date"], "")

    def test_wives_are_serialized_from_first_to_last(self):
        husband = Person.objects.create(full_name="Nguyễn Văn Chồng", gender=Person.Gender.MALE)
        first_wife = Person.objects.create(full_name="Vợ Cả", gender=Person.Gender.FEMALE, is_clan_member=False)
        second_wife = Person.objects.create(full_name="Vợ Hai", gender=Person.Gender.FEMALE, is_clan_member=False)
        third_wife = Person.objects.create(full_name="Vợ Ba", gender=Person.Gender.FEMALE, is_clan_member=False)
        Marriage.objects.create(spouse_one=husband, spouse_two=third_wife, wife_order=3)
        Marriage.objects.create(spouse_one=first_wife, spouse_two=husband, wife_order=1)
        Marriage.objects.create(spouse_one=husband, spouse_two=second_wife, wife_order=2)

        chart = family_chart_data(husband)

        husband_row = next(row for row in chart if row["id"] == str(husband.pk))
        self.assertEqual(
            husband_row["rels"]["spouses"],
            [str(first_wife.pk), str(second_wife.pk), str(third_wife.pk)],
        )
        wife_labels = {row["id"]: row["data"]["wife label"] for row in chart}
        self.assertEqual(wife_labels[str(first_wife.pk)], "Vợ cả")
        self.assertEqual(wife_labels[str(second_wife.pk)], "Vợ 2")
        self.assertEqual(wife_labels[str(third_wife.pk)], "Vợ 3")

    def test_children_are_serialized_by_birth_year_with_unknown_year_last(self):
        root = Person.objects.create(full_name="Thủy tổ", birth_year=1940)
        younger = Person.objects.create(full_name="Người con út", birth_year=1980)
        unknown = Person.objects.create(full_name="Người con chưa rõ")
        older = Person.objects.create(full_name="Người con cả", birth_year=1970)
        ParentChild.objects.create(parent=root, child=younger)
        ParentChild.objects.create(parent=root, child=unknown)
        ParentChild.objects.create(parent=root, child=older)

        chart = family_chart_data(root)

        root_row = next(row for row in chart if row["id"] == str(root.pk))
        self.assertEqual(
            root_row["rels"]["children"],
            [str(older.pk), str(younger.pk), str(unknown.pk)],
        )
        birth_years = {row["id"]: row["data"]["birth year"] for row in chart}
        self.assertEqual(birth_years[str(older.pk)], 1970)
        self.assertIsNone(birth_years[str(unknown.pk)])

    def test_adoptive_relationship_is_serialized_for_both_directions(self):
        root = Person.objects.create(full_name="Cha nuôi", gender=Person.Gender.MALE)
        child = Person.objects.create(full_name="Con nuôi", birth_year=2000)
        ParentChild.objects.create(
            parent=root,
            child=child,
            relationship_type=ParentChild.RelationshipType.ADOPTIVE,
        )

        chart = family_chart_data(root)

        root_row = next(row for row in chart if row["id"] == str(root.pk))
        child_row = next(row for row in chart if row["id"] == str(child.pk))
        self.assertEqual(
            root_row["data"]["child relationship types"][str(child.pk)],
            ParentChild.RelationshipType.ADOPTIVE,
        )
        self.assertEqual(
            child_row["data"]["parent relationship types"][str(root.pk)],
            ParentChild.RelationshipType.ADOPTIVE,
        )
        self.assertTrue(child_row["data"]["adopted"])

    def test_500_people_are_serialized_in_three_queries(self):
        root = Person.objects.create(full_name="Thủy tổ")
        descendants = [
            Person(full_name=f"Thành viên {index:03d}")
            for index in range(MAX_PEOPLE - 1)
        ]
        Person.objects.bulk_create(descendants)
        descendants = list(Person.objects.exclude(pk=root.pk).order_by("full_name"))
        ParentChild.objects.bulk_create(
            [ParentChild(parent=root, child=person) for person in descendants]
        )
        with self.assertNumQueries(3):
            chart = family_chart_data(root)
        self.assertEqual(len(chart), MAX_PEOPLE)
        self.assertEqual(chart[0]["id"], str(root.pk))
