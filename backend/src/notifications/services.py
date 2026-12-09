from uuid import uuid4

from .models import NOTICE_PUBLISHED, NOTICE_WITHDRAWN, ThongBao


def new_notice_id():
    for _ in range(10):
        candidate = f"TB{uuid4().hex[:8].upper()}"
        if not ThongBao.objects.filter(pk=candidate).exists():
            return candidate
    raise RuntimeError("Không thể tạo mã thông báo.")


def create_booking_notification(booking):
    slot = booking.MaKhungGio
    if slot is None:
        return None

    doctor = slot.MaBacSi
    department = doctor.MaKhoa.TenKhoa if doctor.MaKhoa_id else ""
    visit_date = slot.NgayKham.strftime("%d/%m/%Y")
    time_range = f"{slot.GioBatDau:%H:%M} - {slot.GioKetThuc:%H:%M}"
    department_text = f" thuộc {department}" if department else ""
    return ThongBao.objects.create(
        MaThongBao=new_notice_id(),
        MaBenhNhan=booking.MaBenhNhan,
        MaLichHen=booking,
        TieuDe="Bạn có lịch hẹn khám mới",
        NoiDung=(
            f"Bạn có lịch hẹn khám{department_text} với bác sĩ {doctor.HoTen} "
            f"vào ngày {visit_date}, từ {time_range}. Vui lòng đến đúng giờ."
        ),
        LoaiThongBao="NHAC_LICH",
        TrangThai=NOTICE_PUBLISHED,
    )


def withdraw_booking_notifications(booking):
    notices = ThongBao.objects.filter(
        MaLichHen=booking,
        LoaiThongBao="NHAC_LICH",
        TrangThai=NOTICE_PUBLISHED,
    )
    for notice in notices:
        notice.TrangThai = NOTICE_WITHDRAWN
        notice.save(update_fields=["TrangThai"])