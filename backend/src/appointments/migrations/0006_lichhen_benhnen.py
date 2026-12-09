from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("appointments", "0005_lichhen_thoigian_kham"),
    ]

    operations = [
        migrations.AddField(
            model_name="lichhen",
            name="BenhNen",
            field=models.TextField(blank=True, null=True),
        ),
    ]
