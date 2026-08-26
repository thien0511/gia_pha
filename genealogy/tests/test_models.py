from django.core.exceptions import ValidationError
from django.test import TestCase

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
        self.grandparent = Person.objects.create(full_name="Nguyễn Văn A")
        self.parent = Person.objects.create(full_name="Nguyễn Văn B")
        self.child = Person.objects.create(full_name="Nguyễn Văn C")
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


class FamilyChartCapacityTests(TestCase):
    def test_200_people_are_serialized_in_three_queries(self):
        root = Person.objects.create(full_name="Thủy tổ")
        descendants = [Person(full_name=f"Thành viên {index:03d}") for index in range(199)]
        Person.objects.bulk_create(descendants)
        descendants = list(Person.objects.exclude(pk=root.pk).order_by("full_name"))
        ParentChild.objects.bulk_create(
            [ParentChild(parent=root, child=person) for person in descendants]
        )
        with self.assertNumQueries(3):
            chart = family_chart_data(root)
        self.assertEqual(len(chart), 200)
        self.assertEqual(chart[0]["id"], str(root.pk))
