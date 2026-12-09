from datetime import datetime, timedelta

from django.utils import timezone

from src.appointments.booking_config import WEEKDAY_NAMES
from src.appointments.models import (
    APPOINTMENT_CANCELLED,
    APPOINTMENT_CHECKED_IN,
    APPOINTMENT_PENDING,
)
from src.medical_records.models import PhienKham


def appointment_payload(booking):
    slot = booking.MaKhungGio
    visit = (
        PhienKham.objects
        .select_related("MaBacSi", "MaBacSi__MaKhoa")
        .filter(MaLichHen=booking.MaLichHen)
        .first()
    )
    doctor = visit.MaBacSi if visit else slot.MaBacSi if slot else None

    if slot:
        display_date = slot.NgayKham
        visit_time_text = slot.GioBatDau.strftime("%H:%M")
        schedule_time_text = (
            f"{slot.GioBatDau.strftime('%H:%M')} - "
            f"{slot.GioKetThuc.strftime('%H:%M')}"
        )
        scheduled_datetime = timezone.make_aware(
            datetime.combine(slot.NgayKham, slot.GioBatDau),
            timezone.get_current_timezone(),
        )
    else:
        display_date = booking.NgayKham or timezone.localtime(booking.ThoiGianDat).date()
        visit_time_text = None
        schedule_time_text = None
        scheduled_datetime = booking.ThoiGianKham

    now = timezone.now()
    visit_can_cancel = visit is None or (
        visit.TrangThai == 0 and visit.MaTiepTan_id is None
    )
    can_edit_intake = bool(
        booking.TrangThai == APPOINTMENT_PENDING
        and visit
        and visit.TrangThai == 0
        and visit.MaTiepTan_id is None
    )
    within_cancel_window = now <= booking.ThoiGianDat + timedelta(hours=24)
    visit_is_future = not scheduled_datetime or scheduled_datetime > now
    can_cancel = (
        booking.TrangThai == APPOINTMENT_PENDING
        and within_cancel_window
        and visit_is_future
        and visit_can_cancel
    )

    if booking.TrangThai == APPOINTMENT_CANCELLED:
        cancel_reason = "Lịch hẹn đã được hủy."
        booking_status = "Đã hủy"
    elif booking.TrangThai == APPOINTMENT_CHECKED_IN or (visit and visit.MaTiepTan_id):
        cancel_reason = "Lịch hẹn đã được tiếp nhận nên không thể tự hủy."
        booking_status = "Đã check-in"
    elif visit and not visit_can_cancel:
        cancel_reason = "Lịch hẹn đã được tiếp nhận hoặc xử lý nên không thể tự hủy."
        booking_status = "Đang xử lý"
    elif not within_cancel_window:
        cancel_reason = "Đã hết thời hạn hủy 24 giờ kể từ lúc đăng ký."
        booking_status = "Chờ tiếp nhận"
    elif not visit_is_future:
        cancel_reason = "Ngày khám đã đến hoặc đã qua."
        booking_status = "Chờ tiếp nhận"
    else:
        cancel_reason = ""
        booking_status = "Chờ tiếp nhận"

    return {
        "id": booking.MaLichHen,
        "date": display_date.strftime("%d/%m/%Y"),
        "dateISO": display_date.isoformat(),
        "slotId": booking.MaKhungGio_id,
        "bookedAt": timezone.localtime(booking.ThoiGianDat).strftime("%d/%m/%Y %H:%M"),
        "doctorId": doctor.MaBacSi if doctor else None,
        "dateLabel": "Ngày khám" if slot or booking.NgayKham else "Ngày tạo phiếu (lịch cũ chưa lưu ngày khám)",
        "time": visit_time_text or "Chưa xác định",
        "checkedInAt": (
            timezone.localtime(booking.ThoiGianKham).strftime("%d/%m/%Y %H:%M")
            if booking.ThoiGianKham else None
        ),
        "scheduleTime": schedule_time_text or "",
        "scheduleDay": WEEKDAY_NAMES[display_date.weekday()],
        "department": doctor.MaKhoa.TenKhoa if doctor and doctor.MaKhoa_id else "",
        "servicePrice": doctor.MaKhoa.GiaDichVu if doctor and doctor.MaKhoa_id else None,
        "doctor": doctor.HoTen if doctor else "Chưa xác định",
        "status": "Đã check-in" if visit and visit.MaTiepTan_id else booking_status,
        "sessionId": visit.MaPhienKham if visit else None,
        "canEditIntake": can_edit_intake,
        "canCancel": can_cancel,
        "cancelReason": cancel_reason,
    }