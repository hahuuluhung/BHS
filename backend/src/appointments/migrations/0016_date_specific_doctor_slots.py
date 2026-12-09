import calendar
import hashlib
from datetime import date, datetime, timedelta

from django.db import migrations, models
from django.db.models import Count
from django.utils import timezone
import django.db.models.deletion


WEEKDAY_VALUES = {
    "thứ hai": 0,
    "thứ ba": 1,
    "thứ tư": 2,
    "thứ năm": 3,
    "thứ sáu": 4,
    "thứ bảy": 5,
    "chủ nhật": 6,
}
ACTIVE_STATUSES = (0, 1)


def add_months(value, months):
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    return date(year, month, min(value.day, calendar.monthrange(year, month)[1]))


def slot_id_for(doctor_id, visit_date, start_time):
    key = f"{doctor_id}|{visit_date.isoformat()}|{start_time.isoformat()}"
    return f"MKG{hashlib.sha1(key.encode('utf-8')).hexdigest()[:12].upper()}"


def migrate_slots(apps, schema_editor):
    db_alias = schema_editor.connection.alias
    Schedule = apps.get_model("appointments", "LichLamViec")
    Slot = apps.get_model("appointments", "KhungGio")
    Booking = apps.get_model("appointments", "LichHen")

    schedules = list(Schedule.objects.using(db_alias).all())
    schedules_by_id = {schedule.pk: schedule for schedule in schedules}
    old_slots = list(Slot.objects.using(db_alias).select_related("MaLichLamViec"))
    old_slots_by_id = {slot.pk: slot for slot in old_slots}
    definitions_by_schedule = {}
    for slot in old_slots:
        definitions_by_schedule.setdefault(slot.MaLichLamViec_id, []).append(slot)

    slots_by_key = {}

    def create_slot(doctor_id, visit_date, start_time, end_time, capacity, active, schedule_id):
        key = (doctor_id, visit_date, start_time)
        if key in slots_by_key:
            return slots_by_key[key]
        slot, _ = Slot.objects.using(db_alias).get_or_create(
            MaKhungGio=slot_id_for(doctor_id, visit_date, start_time),
            defaults={
                "MaBacSi_id": doctor_id,
                "NgayKham": visit_date,
                "GioBatDau": start_time,
                "GioKetThuc": end_time,
                "SoLuotToiDa": capacity,
                "SoLuotDaDat": 0,
                "TrangThai": active,
                "MaLichLamViec_id": schedule_id,
            },
        )
        slots_by_key[key] = slot
        return slot

    today = timezone.localdate()
    last_day = add_months(today, 3)
    visit_date = today
    while visit_date <= last_day:
        for schedule in schedules:
            weekday = WEEKDAY_VALUES.get((schedule.NgayLamViec or "").strip().casefold())
            if (
                schedule.TrangThai != 1
                or schedule.MaBacSi_id is None
                or weekday != visit_date.weekday()
                or schedule.GioKetThuc <= schedule.GioBatDau
            ):
                continue
            definitions = definitions_by_schedule.get(schedule.pk, [])
            if definitions:
                for definition in definitions:
                    create_slot(
                        schedule.MaBacSi_id,
                        visit_date,
                        definition.GioBatDau,
                        definition.GioKetThuc,
                        definition.SoLuotToiDa,
                        definition.TrangThai,
                        schedule.pk,
                    )
            else:
                slot_start = datetime.combine(visit_date, schedule.GioBatDau)
                schedule_end = datetime.combine(visit_date, schedule.GioKetThuc)
                while slot_start + timedelta(hours=1) <= schedule_end:
                    slot_end = slot_start + timedelta(hours=1)
                    create_slot(
                        schedule.MaBacSi_id,
                        visit_date,
                        slot_start.time(),
                        slot_end.time(),
                        10,
                        1,
                        schedule.pk,
                    )
                    slot_start = slot_end
        visit_date += timedelta(days=1)

    bookings = Booking.objects.using(db_alias).all().order_by("MaLichHen")
    for booking in bookings.iterator():
        old_slot = old_slots_by_id.get(booking.MaKhungGio_id)
        if old_slot is None:
            continue
        schedule = schedules_by_id.get(old_slot.MaLichLamViec_id)
        visit_datetime = booking.ThoiGianKham
        if visit_datetime and timezone.is_aware(visit_datetime):
            visit_datetime = timezone.localtime(visit_datetime)
        visit_date = visit_datetime.date() if visit_datetime else booking.NgayKham
        if schedule is None or schedule.MaBacSi_id is None or visit_date is None:
            Booking.objects.using(db_alias).filter(pk=booking.pk).update(MaKhungGio_id=None)
            continue

        new_slot = create_slot(
            schedule.MaBacSi_id,
            visit_date,
            old_slot.GioBatDau,
            old_slot.GioKetThuc,
            old_slot.SoLuotToiDa,
            old_slot.TrangThai,
            schedule.pk,
        )
        Booking.objects.using(db_alias).filter(pk=booking.pk).update(MaKhungGio_id=new_slot.pk)

    old_slot_ids = [slot.pk for slot in old_slots]
    Booking.objects.using(db_alias).filter(MaKhungGio_id__in=old_slot_ids).update(MaKhungGio_id=None)
    Slot.objects.using(db_alias).filter(MaBacSi__isnull=True).delete()

    booking_counts = dict(
        Booking.objects.using(db_alias)
        .filter(MaKhungGio__isnull=False, TrangThai__in=ACTIVE_STATUSES)
        .values("MaKhungGio_id")
        .annotate(total=Count("MaLichHen"))
        .values_list("MaKhungGio_id", "total")
    )
    slots = list(Slot.objects.using(db_alias).all())
    for slot in slots:
        slot.SoLuotDaDat = booking_counts.get(slot.pk, 0)
    Slot.objects.using(db_alias).bulk_update(slots, ("SoLuotDaDat",), batch_size=1000)


class Migration(migrations.Migration):

    dependencies = [
        ("appointments", "0015_khung_gio_trang_thai"),
        ("organization", "0003_vaitro_alter_bacsi_mataikhoan_dieuduong_tieptan_and_more"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="khunggio",
            name="unique_schedule_slot_start",
        ),
        migrations.AddField(
            model_name="khunggio",
            name="MaBacSi",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="KhungGio",
                to="organization.bacsi",
            ),
        ),
        migrations.AddField(
            model_name="khunggio",
            name="NgayKham",
            field=models.DateField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="khunggio",
            name="SoLuotDaDat",
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.RunPython(migrate_slots, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="khunggio",
            name="MaBacSi",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="KhungGio",
                to="organization.bacsi",
            ),
        ),
        migrations.AlterField(
            model_name="khunggio",
            name="NgayKham",
            field=models.DateField(),
        ),
        migrations.RemoveField(
            model_name="khunggio",
            name="MaLichLamViec",
        ),
        migrations.AlterModelOptions(
            name="khunggio",
            options={"ordering": ("NgayKham", "GioBatDau")},
        ),
        migrations.AddConstraint(
            model_name="khunggio",
            constraint=models.UniqueConstraint(
                fields=("MaBacSi", "NgayKham", "GioBatDau"),
                name="unique_doctor_date_slot_start",
            ),
        ),
    ]