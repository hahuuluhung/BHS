from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("medical_records", "0009_optional_conclusion_recommendations"),
    ]

    operations = [
        migrations.RenameField(
            model_name="ketquakham",
            old_name="KetQuaKhamLamSang",
            new_name="KetQuaKham",
        ),
    ]