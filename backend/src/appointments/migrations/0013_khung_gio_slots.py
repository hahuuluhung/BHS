from datetime import date, datetime, timedelta

from django.db import migrations, models
from django.db.models import F, Q
import django.db.models.deletion
from django.utils import timezone


def create_slots_and_link_bookings(apps, schema_editor):
    db_alias = schema_editor.connection.alias
    LichLamViec = apps.get_model("appointments", "LichLamViec")
    KhungGio = apps.get_model("appointments", "KhungGio")
    LichHen = apps.get_model("appointments", "LichHen")
    duration = timedelta(minutes=60)
    slots_by_schedule = {}

    for schedule in LichLamViec.objects.using(db_alias).all():
        schedule_start = datetime.combine(date.min, schedule.GioBatDau)
        schedule_end = datetime.combine(date.min, schedule.GioKetThuc)
        slot_start = schedule_start
        schedule_slots = []
        slot_number = 1

        while slot_start + duration <= schedule_end:
            slot_end = slot_start + duration
            slot_id = f"{schedule.pk}-{slot_number:02d}"
            slot, _ = KhungGio.objects.using(db_alias).update_or_create(
                MaKhungGio=slot_id,
                defaults={
                    "MaLichLamViec_id": schedule.pk,
                    "GioBatDau": slot_start.time(),
                    "GioKetThuc": slot_end.time(),
                    "SoLuotToiDa": 10,
                },
            )
            schedule_slots.append(slot)
            slot_start = slot_end
            slot_number += 1

        slots_by_schedule[schedule.pk] = schedule_slots

    for booking in LichHen.objects.using(db_alias).filter(
        ThoiGianKham__isnull=False,
        MaKhungGio__isnull=True,
    ).iterator():
        visit_time = timezone.localtime(booking.ThoiGianKham).time().replace(tzinfo=None)
        slot = next(
            (
                item
                for item in slots_by_schedule.get(booking.MaLichLamViec_id, [])
                if item.GioBatDau <= visit_time < item.GioKetThuc
            ),
            None,
        )
        if slot:
            LichHen.objects.using(db_alias).filter(pk=booking.pk).update(
                MaKhungGio_id=slot.pk,
            )


class Migration(migrations.Migration):

    dependencies = [
        ("appointments", "0012_capacity_by_shift_note"),
    ]

    operations = [
        migrations.CreateModel(
            name="KhungGio",
            fields=[
                (
                    "MaKhungGio",
                    models.CharField(max_length=15, primary_key=True, serialize=False),
                ),
                ("GioBatDau", models.TimeField()),
                ("GioKetThuc", models.TimeField()),
                ("SoLuotToiDa", models.PositiveIntegerField(default=10)),
                (
                    "MaLichLamViec",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="KhungGio",
                        to="appointments.lichlamviec",
                    ),
                ),
            ],
            options={
                "ordering": ("GioBatDau",),
                "constraints": [
                    models.UniqueConstraint(
                        fields=("MaLichLamViec", "GioBatDau"),
                        name="unique_schedule_slot_start",
                    ),
                    models.CheckConstraint(
                        condition=Q(GioKetThuc__gt=F("GioBatDau")),
                        name="slot_end_after_start",
                    ),
                ],
            },
        ),
        migrations.AddField(
            model_name="lichhen",
            name="MaKhungGio",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="LichHen",
                to="appointments.khunggio",
            ),
        ),
        migrations.RunPython(create_slots_and_link_bookings, migrations.RunPython.noop),
    ]