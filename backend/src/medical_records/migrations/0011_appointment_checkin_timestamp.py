from django.db import migrations


def normalize_appointment_checkin_times(apps, schema_editor):
    database = schema_editor.connection.alias
    Appointment = apps.get_model("appointments", "LichHen")
    Visit = apps.get_model("medical_records", "PhienKham")

    Appointment.objects.using(database).filter(
        TrangThai__in=(0, 2),
        ThoiGianKham__isnull=False,
    ).update(ThoiGianKham=None)

    for appointment in Appointment.objects.using(database).filter(TrangThai=1).iterator():
        visit = (
            Visit.objects.using(database)
            .filter(MaLichHen=appointment.pk)
            .order_by("MaPhienKham")
            .first()
        )
        checkin_time = visit.ThoiGianBatDau if visit else None
        if appointment.ThoiGianKham != checkin_time:
            Appointment.objects.using(database).filter(pk=appointment.pk).update(
                ThoiGianKham=checkin_time
            )


class Migration(migrations.Migration):

    dependencies = [
        ("appointments", "0016_date_specific_doctor_slots"),
        ("medical_records", "0010_rename_ketquakhamlamsang_ketquakham"),
    ]

    operations = [
        migrations.RunPython(normalize_appointment_checkin_times, migrations.RunPython.noop),
    ]