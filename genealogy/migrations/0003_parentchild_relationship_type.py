from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("genealogy", "0002_add_wife_order"),
    ]

    operations = [
        migrations.AddField(
            model_name="parentchild",
            name="relationship_type",
            field=models.CharField(
                choices=[("biological", "Con ruột"), ("adoptive", "Con nuôi")],
                default="biological",
                max_length=10,
                verbose_name="Loại quan hệ",
            ),
        ),
    ]
