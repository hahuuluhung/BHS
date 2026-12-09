from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("appointments", "0014_appointment_slots_only"),
    ]

    operations = [
        migrations.AddField(
            model_name="khunggio",
            name="TrangThai",
            field=models.IntegerField(default=1),
        ),
    ]