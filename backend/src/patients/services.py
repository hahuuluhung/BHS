from datetime import date
from uuid import uuid4

from django.shortcuts import get_object_or_404
from django.utils import timezone

from .models import BenhNhan


def new_patient_code():
    available_length = BenhNhan._meta.pk.max_length - 2
    for _ in range(10):
        value = f"BN{uuid4().hex[:available_length].upper()}"
        if not BenhNhan.objects.filter(pk=value).exists():
            return value
    raise RuntimeError("Không thể tạo mã hồ sơ. Vui lòng thử lại.")


def validate_patient_data(data, require_email_address=False):
    if not isinstance(data, dict):
        raise ValueError("Thông tin bệnh nhân không hợp lệ.")
    name = str(data.get("HoTen", "")).strip()
    phone = str(data.get("SoDienThoai") or "").strip()
    cccd = str(data.get("CCCD", "")).strip()
    raw_dob = str(data.get("NgaySinh", "")).strip()
    if not name or not cccd or not raw_dob:
        raise ValueError("Vui lòng nhập họ tên, ngày sinh và CCCD.")
    if len(name) > 20:
        raise ValueError("Họ tên không được vượt quá 20 ký tự.")
    if phone and (len(phone) > 10 or not phone.isdigit()):
        raise ValueError("Số điện thoại phải có tối đa 10 chữ số.")
    if len(cccd) != 12 or not cccd.isdigit():
        raise ValueError("Số CCCD phải gồm đúng 12 chữ số.")
    try:
        dob = date.fromisoformat(raw_dob)
    except ValueError as error:
        raise ValueError("Ngày sinh không hợp lệ.") from error
    if dob > timezone.localdate():
        raise ValueError("Ngày sinh không thể ở trong tương lai.")

    gender_value = data.get("GioiTinh", 0)
    gender_map = {"Nam": 0, "Nữ": 1, "Khác": 2}
    if isinstance(gender_value, str) and gender_value in gender_map:
        gender_value = gender_map[gender_value]
    try:
        gender = int(gender_value)
    except (TypeError, ValueError) as error:
        raise ValueError("Giới tính không hợp lệ.") from error
    if gender not in {0, 1, 2}:
        raise ValueError("Giới tính không hợp lệ.")

    email = str(data.get("Email", "")).strip()
    address = str(data.get("DiaChi", "")).strip()
    if require_email_address and (not email or not address):
        raise ValueError("Email và địa chỉ là bắt buộc khi đăng ký tài khoản.")
    if len(email) > 50 or len(address) > 50:
        raise ValueError("Email hoặc địa chỉ vượt quá độ dài cho phép.")

    return {
        "HoTen": name,
        "NgaySinh": dob,
        "GioiTinh": gender,
        "CCCD": cccd,
        "SoDienThoai": phone,
        "DiaChi": address,
        "Email": email,
    }


def create_patient_profile(data, account=None):
    patient_data = validate_patient_data(data)
    duplicate_patient = BenhNhan.objects.filter(CCCD=patient_data["CCCD"])
    if patient_data["SoDienThoai"]:
        duplicate_patient = duplicate_patient | BenhNhan.objects.filter(
            SoDienThoai=patient_data["SoDienThoai"]
        )
    if duplicate_patient.exists():
        raise ValueError("CCCD hoặc số điện thoại đã được đăng ký.")
    return BenhNhan.objects.create(
        MaBenhNhan=new_patient_code(),
        MaTaiKhoan=account,
        **patient_data,
    )


def get_patient_for_account(account):
    return get_object_or_404(
        BenhNhan.objects.select_related("MaTaiKhoan"),
        MaTaiKhoan=account,
    )