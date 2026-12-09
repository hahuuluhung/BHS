from uuid import uuid4

from .constants import VISIT_WAITING
from .models import PhienKham


def new_clinical_record_code(model, prefix):
    available_length = model._meta.pk.max_length - len(prefix)
    for _ in range(10):
        value = f"{prefix}{uuid4().hex[:available_length].upper()}"
        if not model.objects.filter(pk=value).exists():
            return value
    raise RuntimeError("Không thể tạo mã hồ sơ. Vui lòng thử lại.")


def create_visit_for_booking(booking):
    existing = PhienKham.objects.filter(MaLichHen=booking.MaLichHen).first()
    if existing:
        return existing
    slot = booking.MaKhungGio
    if slot is None:
        return None
    return PhienKham.objects.create(
        MaPhienKham=new_clinical_record_code(PhienKham, "PK"),
        MaBenhNhan=booking.MaBenhNhan,
        MaBacSi=slot.MaBacSi,
        MaLichHen=booking.MaLichHen,
        TrangThai=VISIT_WAITING,
    )