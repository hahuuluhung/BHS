from django.db import migrations, models


def migrate_appointment_statuses(apps, schema_editor):
    db_alias = schema_editor.connection.alias
    LichHen = apps.get_model("appointments", "LichHen")
    PhienKham = apps.get_model("medical_records", "PhienKham")

    bookings = LichHen.objects.using(db_alias)
    bookings.filter(TrangThai=0).update(TrangThai=2)

    checked_in_ids = (
        PhienKham.objects.using(db_alias)
        .filter(MaTiepTan__isnull=False)
        .exclude(MaLichHen__isnull=True)
        .values_list("MaLichHen", flat=True)
    )
    bookings.filter(TrangThai=1).exclude(MaLichHen__in=checked_in_ids).update(TrangThai=0)


def reverse_appointment_statuses(apps, schema_editor):
    db_alias = schema_editor.connection.alias
    LichHen = apps.get_model("appointments", "LichHen")
    bookings = LichHen.objects.using(db_alias)
    bookings.filter(TrangThai=2).update(TrangThai=0)
    bookings.filter(TrangThai=0).update(TrangThai=1)


class Migration(migrations.Migration):

    dependencies = [
        ("appointments", "0010_alter_lichhen_lydokham"),
        ("medical_records", "0005_support_walkin_and_clinical_workflow"),
    ]

    operations = [
        migrations.RunPython(migrate_appointment_statuses, reverse_appointment_statuses),
        migrations.AlterField(
            model_name="lichhen",
            name="TrangThai",
            field=models.IntegerField(default=0),
        ),
    ]