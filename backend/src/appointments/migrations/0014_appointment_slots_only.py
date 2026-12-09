from django.db import migrations, models
from django.utils import timezone
import django.db.models.deletion


def backfill_appointment_slots(apps, schema_editor):
    db_alias = schema_editor.connection.alias
    LichHen = apps.get_model("appointments", "LichHen")
    KhungGio = apps.get_model("appointments", "KhungGio")

    for booking in LichHen.objects.using(db_alias).filter(
        MaKhungGio__isnull=True,
        ThoiGianKham__isnull=False,
    ).select_related("MaLichLamViec").iterator():
        visit_datetime = booking.ThoiGianKham
        if timezone.is_aware(visit_datetime):
            visit_datetime = timezone.localtime(visit_datetime)
        visit_time = visit_datetime.time().replace(tzinfo=None)
        slot = KhungGio.objects.using(db_alias).filter(
            MaLichLamViec_id=booking.MaLichLamViec_id,
            GioBatDau__lte=visit_time,
            GioKetThuc__gt=visit_time,
        ).first()
        if slot:
            LichHen.objects.using(db_alias).filter(pk=booking.pk).update(
                MaKhungGio_id=slot.pk,
            )


class Migration(migrations.Migration):

    dependencies = [
        ("appointments", "0013_khung_gio_slots"),
    ]

    operations = [
        migrations.RunPython(backfill_appointment_slots, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="lichlamviec",
            name="GioBatDau",
            field=models.TimeField(),
        ),
        migrations.AlterField(
            model_name="lichlamviec",
            name="GioKetThuc",
            field=models.TimeField(),
        ),
        migrations.AlterField(
            model_name="lichhen",
            name="MaKhungGio",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="LichHen",
                to="appointments.khunggio",
            ),
        ),
        migrations.RemoveField(
            model_name="lichlamviec",
            name="SoLuotToiDa",
        ),
        migrations.RemoveField(
            model_name="lichhen",
            name="MaLichLamViec",
        ),
        migrations.RemoveField(
            model_name="lichhen",
            name="LyDoKham",
        ),
        migrations.RemoveField(
            model_name="lichhen",
            name="BenhNen",
        ),
    ]