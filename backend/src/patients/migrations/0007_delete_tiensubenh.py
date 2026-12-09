from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("patients", "0006_optional_patient_phone"),
    ]

    operations = [
        migrations.DeleteModel(
            name="TienSuBenh",
        ),
    ]