import calendar
import hashlib
from datetime import date, datetime, timedelta

from django.db.models import F, Q
from django.utils import timezone

from .models import WEEKDAY_CHOICES

WEEKDAY_NAMES = tuple(label for _, label in WEEKDAY_CHOICES)
WEEKDAY_LABELS = dict(WEEKDAY_CHOICES)
WEEKDAY_VALUES = {label.casefold(): value for value, label in WEEKDAY_CHOICES}
SLOT_DURATION = timedelta(hours=1)
SLOT_CAPACITY = 10


def weekday_code(value):
    if isinstance(value, str):
        return WEEKDAY_VALUES.get(value.strip().casefold())
    return value if value in WEEKDAY_LABELS else None


def weekday_index(value):
    code = weekday_code(value)
    return (code + 5) % 7 if code is not None else None


def weekday_code_for_date(value):
    return (value.weekday() + 1) % 7 + 1


def make_slot_id(doctor_id, visit_date, start_time):
    key = f"{doctor_id}|{visit_date.isoformat()}|{start_time.isoformat()}"
    return f"MKG{hashlib.sha1(key.encode('utf-8')).hexdigest()[:12].upper()}"


def iter_slot_ranges(weekday, schedule_start, schedule_end, start_date, end_date):
    python_weekday = weekday_index(weekday)
    if python_weekday is None or start_date > end_date:
        return

    visit_date = start_date
    while visit_date <= end_date:
        if visit_date.weekday() == python_weekday:
            slot_start = datetime.combine(visit_date, schedule_start)
            day_end = datetime.combine(visit_date, schedule_end)
            while slot_start < day_end:
                slot_end = min(slot_start + SLOT_DURATION, day_end)
                yield visit_date, slot_start.time(), slot_end.time()
                slot_start = slot_end
        visit_date += timedelta(days=1)


def cleanup_expired_slots(start_date):
    """Delete unused expired slots and deactivate those retaining appointment history."""
    from .models import KhungGio

    expired_slots = KhungGio.objects.filter(NgayKham__lt=start_date)
    deleted, _ = expired_slots.filter(
        SoLuotDaDat=0,
        LichHen__isnull=True,
    ).delete()
    expired_slots.update(TrangThai=0)
    return deleted


def doctors_on_duty(at=None):
    """Return active doctors whose weekly shift includes the given local time."""
    from .models import LichLamViec

    current_time = at or timezone.localtime()
    return set(
        LichLamViec.objects.filter(
            TrangThai=1,
            Thu=weekday_code_for_date(current_time),
            GioBatDau__lte=current_time.time(),
            GioKetThuc__gt=current_time.time(),
            MaBacSi__MaTaiKhoan__TrangThai=1,
            MaBacSi__MaKhoa__TrangThai=1,
        ).values_list("MaBacSi_id", flat=True)
    )


def ensure_slots_for_range(start_date, end_date):
    """Create missing date-specific slots from active weekly doctor schedules."""
    if start_date > end_date:
        return 0

    from .models import KhungGio, LichLamViec

    schedules = list(
        LichLamViec.objects.filter(
            TrangThai=1,
            MaBacSi__MaKhoa__TrangThai=1,
            GioKetThuc__gt=F("GioBatDau"),
        ).select_related("MaBacSi")
    )
    rows = []
    for schedule in schedules:
        for visit_date, slot_start, slot_end in iter_slot_ranges(
            schedule.Thu,
            schedule.GioBatDau,
            schedule.GioKetThuc,
            start_date,
            end_date,
        ):
            rows.append(KhungGio(
                MaKhungGio=make_slot_id(schedule.MaBacSi_id, visit_date, slot_start),
                MaBacSi_id=schedule.MaBacSi_id,
                NgayKham=visit_date,
                GioBatDau=slot_start,
                GioKetThuc=slot_end,
                SoLuotToiDa=SLOT_CAPACITY,
                SoLuotDaDat=0,
                TrangThai=1,
            ))

    KhungGio.objects.bulk_create(rows, ignore_conflicts=True, batch_size=1000)
    return len(rows)


def add_months(value, months):
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def booking_window(value):
    month_start = value.replace(day=1)
    return value, add_months(month_start, 3) - timedelta(days=1)


def sync_next_slot_month(today=None):
    """Generate the new third month only when it has no saved slots yet."""
    from django.db import transaction

    from .models import KhungGio

    today = today or timezone.localdate()
    month_start = add_months(today.replace(day=1), 2)
    month_end = add_months(month_start, 1) - timedelta(days=1)

    with transaction.atomic():
        cleanup_expired_slots(today)
        if KhungGio.objects.filter(NgayKham__range=(month_start, month_end)).exists():
            return month_start, 0, False

        created_slots = ensure_slots_for_range(month_start, month_end)
        return month_start, created_slots, True