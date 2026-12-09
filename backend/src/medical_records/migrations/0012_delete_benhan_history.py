from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("medical_records", "0011_appointment_checkin_timestamp"),
        ("patients", "0007_delete_tiensubenh"),
    ]

    operations = [
        migrations.DeleteModel(
            name="BenhAn",
        ),
    ]