from django.db import migrations


def promote_children_of_clan_fathers(apps, schema_editor):
    Person = apps.get_model("genealogy", "Person")
    ParentChild = apps.get_model("genealogy", "ParentChild")
    child_ids = ParentChild.objects.filter(
        parent__is_clan_member=True,
        parent__gender="male",
        child__is_clan_member=False,
    ).values_list("child_id", flat=True)
    Person.objects.filter(pk__in=child_ids).update(is_clan_member=True)


class Migration(migrations.Migration):

    dependencies = [
        ("genealogy", "0003_parentchild_relationship_type"),
    ]

    operations = [
        migrations.RunPython(
            promote_children_of_clan_fathers,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
