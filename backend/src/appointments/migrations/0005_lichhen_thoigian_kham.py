from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("appointments", "0004_enable_multiple_clinical_bookings"),
    ]

    operations = [
        migrations.AddField(
            model_name="lichhen",
            name="ThoiGianKham",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
