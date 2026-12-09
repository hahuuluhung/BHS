from datetime import time

from django.db import migrations


def update_shift_capacities(apps, schema_editor):
    db_alias = schema_editor.connection.alias
    Schedule = apps.get_model("appointments", "LichLamViec")
    schedules = list(Schedule.objects.using(db_alias).all())

    for schedule in schedules:
        note = (schedule.GhiChu or "").strip().casefold()
        if note.startswith("ca sáng"):
            schedule.SoLuotToiDa = 40
            if schedule.GioBatDau == time(8, 0) and schedule.GioKetThuc == time(11, 30):
                schedule.GioKetThuc = time(12, 0)
        elif note.startswith("ca chiều"):
            schedule.SoLuotToiDa = 30

    Schedule.objects.using(db_alias).bulk_update(
        schedules,
        ("SoLuotToiDa", "GioKetThuc"),
    )


class Migration(migrations.Migration):

    dependencies = [
        ("appointments", "0011_appointment_checkin_status"),
    ]

    operations = [
        migrations.RunPython(update_shift_capacities, migrations.RunPython.noop),
    ]