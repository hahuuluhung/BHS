from datetime import date

from django.contrib.auth.hashers import make_password
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from src.accounts.models import TaiKhoanBenhNhan, TaiKhoanNhanSu
from src.accounts.password_policy import validate_new_password
from src.accounts.permissions import IsAdminSession
from src.admin_api_utils import active, new_id, paginated, text
from src.appointments.models import (
    APPOINTMENT_CHECKED_IN,
    APPOINTMENT_PENDING,
    KhungGio,
    LichHen,
)
from src.audit_logs.models import NhatKyHeThong
from src.medical_records.models import PhienKham
from src.organization.models import BacSi, DieuDuong, KhoaChuyenKhoa, TiepTan, VaiTro
from src.patients.models import BenhNhan


PROFILE_MODELS = {
    "BS": (BacSi, "bacsi", "Bác sĩ"),
    "DD": (DieuDuong, "dieuduong", "Điều dưỡng"),
    "TT": (TiepTan, "tieptan", "Tiếp tân"),
}


def _password(data, *, required=False):
    value = data.get("password", "")
    if not value and not required:
        return None
    return validate_new_password(value)


def _profile_is_referenced(profile):
    return any(
        relation.related_model.objects.filter(**{relation.field.name: profile}).exists()
        for relation in profile._meta.related_objects
    )


def _staff_item(account):
    role_code = account.MaVaiTro_id or ""
    profile_config = PROFILE_MODELS.get(role_code)
    profile = None
    if profile_config:
        try:
            profile = getattr(account, profile_config[1])
        except profile_config[0].DoesNotExist:
            pass
    department = getattr(profile, "MaKhoa", None) if profile else None
    return {
        "accountId": account.MaTaiKhoan,
        "profileId": getattr(profile, profile_config[0]._meta.pk.name) if profile and profile_config else "",
        "username": account.TenDangNhap,
        "roleCode": role_code,
        "roleName": profile_config[2] if profile_config else "Chưa gán vai trò",
        "active": bool(account.TrangThai),
        "name": getattr(profile, "HoTen", "") if profile else "",
        "email": getattr(profile, "Email", "") if profile else "",
        "phone": getattr(profile, "SoDienThoai", "") if profile else "",
        "departmentId": getattr(profile, "MaKhoa_id", None) if profile else None,
        "departmentName": department.TenKhoa if department else "",
        "specialty": getattr(profile, "ChuyenMon", "") if profile else "",
        "degree": getattr(profile, "HocVi", "") if profile else "",
        "license": getattr(profile, "SoChungChi", "") if profile else "",
        "photo": getattr(profile, "Hinh", "") if profile else "",
        "hireDate": profile.NgayVaoLam.isoformat() if profile and profile.NgayVaoLam else "",
    }


class AdminOverviewAPIView(APIView):
    permission_classes = [IsAdminSession]

    def get(self, request):
        return Response({
            "patients": BenhNhan.objects.count(),
            "activePatientAccounts": TaiKhoanBenhNhan.objects.filter(TrangThai=1).count(),
            "staff": TaiKhoanNhanSu.objects.count(),
            "activeStaff": TaiKhoanNhanSu.objects.filter(TrangThai=1).count(),
            "departments": KhoaChuyenKhoa.objects.count(),
            "doctors": BacSi.objects.count(),
            "nurses": DieuDuong.objects.count(),
            "receptionists": TiepTan.objects.count(),
            "appointments": LichHen.objects.count(),
            "pendingAppointments": LichHen.objects.filter(TrangThai=APPOINTMENT_PENDING).count(),
            "checkedInAppointments": LichHen.objects.filter(TrangThai=APPOINTMENT_CHECKED_IN).count(),
            "visits": PhienKham.objects.count(),
            "activeSlots": KhungGio.objects.filter(TrangThai=1).count(),
            "auditEvents": NhatKyHeThong.objects.count(),
        })


class AdminStaffAPIView(APIView):
    permission_classes = [IsAdminSession]

    def get(self, request):
        queryset = TaiKhoanNhanSu.objects.select_related(
            "MaVaiTro", "bacsi__MaKhoa", "dieuduong__MaKhoa", "tieptan",
        ).order_by("TenDangNhap")
        query = request.query_params.get("q", "").strip()
        if query:
            queryset = queryset.filter(
                Q(TenDangNhap__icontains=query)
                | Q(bacsi__HoTen__icontains=query)
                | Q(dieuduong__HoTen__icontains=query)
                | Q(tieptan__HoTen__icontains=query)
            )
        role = request.query_params.get("role")
        if role:
            queryset = queryset.filter(MaVaiTro_id=role)
        return Response(paginated(request, queryset, _staff_item))

    @transaction.atomic
    def post(self, request):
        data = request.data
        try:
            username = text(data, "username", required=True, limit=20)
            password = _password(data, required=True)
            role_code = text(data, "roleCode", required=True)
            name = text(data, "name", required=True, limit=100)
            email = text(data, "email", required=True, limit=100)
            phone = text(data, "phone", limit=10)
            if TaiKhoanNhanSu.objects.filter(TenDangNhap=username).exists():
                raise ValueError("Tên đăng nhập đã được sử dụng.")
            if role_code not in PROFILE_MODELS:
                raise ValueError("Vai trò nhân sự không hợp lệ.")
            department = None
            department_id = data.get("departmentId")
            if role_code == "BS" and not department_id:
                raise ValueError("Bác sĩ cần được gán chuyên khoa.")
            if department_id:
                department = get_object_or_404(KhoaChuyenKhoa, pk=department_id)
            role = get_object_or_404(VaiTro, pk=role_code)
            profile_model, _, _ = PROFILE_MODELS[role_code]
            profile_values = {
                "HoTen": name,
                "Email": email,
                "SoDienThoai": phone,
            }
            if role_code in {"BS", "DD"}:
                profile_values["MaKhoa"] = department
            if role_code == "BS":
                profile_values.update({
                    "ChuyenMon": text(data, "specialty", limit=100),
                    "HocVi": text(data, "degree", limit=100),
                    "SoChungChi": text(data, "license", limit=20),
                    "Hinh": text(data, "photo", limit=1000),
                })
            with transaction.atomic():
                account = TaiKhoanNhanSu.objects.create(
                    MaTaiKhoan=new_id(TaiKhoanNhanSu, "NS"),
                    TenDangNhap=username,
                    MatKhau=make_password(password),
                    MaVaiTro=role,
                    TrangThai=active(data),
                )
                profile_values["MaTaiKhoan"] = account
                profile_model.objects.create(
                    **{profile_model._meta.pk.name: new_id(profile_model, role_code)},
                    **profile_values,
                )
        except (ValueError, IntegrityError) as error:
            return Response({"detail": str(error) or "Không thể tạo tài khoản."}, status=status.HTTP_400_BAD_REQUEST)

        return Response(_staff_item(account), status=status.HTTP_201_CREATED)


class AdminStaffDetailAPIView(APIView):
    permission_classes = [IsAdminSession]

    @transaction.atomic
    def patch(self, request, account_id):
        account = get_object_or_404(TaiKhoanNhanSu.objects.select_related("MaVaiTro"), pk=account_id)
        role_code = account.MaVaiTro_id or ""
        profile_config = PROFILE_MODELS.get(role_code)
        if not profile_config:
            return Response({"detail": "Tài khoản chưa có vai trò nhân sự hợp lệ."}, status=400)
        profile_model, profile_key, _ = profile_config
        try:
            profile = getattr(account, profile_key)
        except profile_model.DoesNotExist:
            return Response({"detail": "Tài khoản chưa có hồ sơ nhân sự."}, status=400)

        data = request.data
        if "password" in data:
            return Response({"detail": "Admin không được phép thay đổi mật khẩu nhân sự."}, status=400)
        editable_fields = {"username", "roleCode", "active", "name", "email", "phone", "departmentId", "specialty", "degree", "license", "photo", "hireDate"}
        if set(data) - editable_fields:
            return Response({"detail": "Thông tin cập nhật nhân sự không hợp lệ."}, status=400)
        try:
            new_role_code = text(data, "roleCode", current=role_code, required=True)
            new_profile_config = PROFILE_MODELS.get(new_role_code)
            if not new_profile_config:
                raise ValueError("Vai trò nhân sự không hợp lệ.")
            role_changed = new_role_code != role_code
            if role_changed and _profile_is_referenced(profile):
                raise ValueError("Không thể đổi vai trò vì hồ sơ này đã được liên kết với lịch làm việc hoặc dữ liệu nghiệp vụ.")

            if role_changed:
                new_profile_model, new_profile_key, _ = new_profile_config
                try:
                    getattr(account, new_profile_key)
                except new_profile_model.DoesNotExist:
                    pass
                else:
                    raise ValueError("Tài khoản đã có hồ sơ cho vai trò này.")
                new_profile = new_profile_model(
                    **{new_profile_model._meta.pk.name: new_id(new_profile_model, new_role_code)},
                    MaTaiKhoan=account,
                )
            else:
                new_profile = profile

            if "username" in data:
                username = text(data, "username", required=True, limit=20)
                if TaiKhoanNhanSu.objects.exclude(pk=account.pk).filter(TenDangNhap=username).exists():
                    raise ValueError("Tên đăng nhập đã được sử dụng.")
                account.TenDangNhap = username
            if "active" in data:
                account.TrangThai = active(data, current=account.TrangThai)
            if role_changed:
                account.MaVaiTro = get_object_or_404(VaiTro, pk=new_role_code)
            for key, field, limit, required in (
                ("name", "HoTen", 100, True),
                ("email", "Email", 100, True),
                ("phone", "SoDienThoai", 10, False),
            ):
                if key in data or role_changed:
                    current_value = getattr(profile, field, "") if role_changed else getattr(new_profile, field, getattr(profile, field, ""))
                    setattr(new_profile, field, text(data, key, current=current_value, required=required, limit=limit))
            if new_role_code in {"BS", "DD"}:
                current_department_id = getattr(new_profile, "MaKhoa_id", None) or getattr(profile, "MaKhoa_id", None)
                department_id = data.get("departmentId", current_department_id) or None
                if new_role_code == "BS" and not department_id:
                    raise ValueError("Bác sĩ cần được gán chuyên khoa.")
                new_profile.MaKhoa = get_object_or_404(KhoaChuyenKhoa, pk=department_id) if department_id else None
            if new_role_code == "BS":
                for key, field, limit in (("specialty", "ChuyenMon", 100), ("degree", "HocVi", 100), ("license", "SoChungChi", 20), ("photo", "Hinh", 1000)):
                    current_value = getattr(new_profile, field, getattr(profile, field, ""))
                    if key in data or role_changed:
                        setattr(new_profile, field, text(data, key, current=current_value, limit=limit))
            if "hireDate" in data:
                try:
                    new_profile.NgayVaoLam = date.fromisoformat(text(data, "hireDate", required=True))
                except ValueError as error:
                    raise ValueError("Ngày vào làm không hợp lệ.") from error
            elif role_changed:
                new_profile.NgayVaoLam = profile.NgayVaoLam
            with transaction.atomic():
                if role_changed:
                    profile.delete()
                account.save()
                new_profile.save()
        except (ValueError, IntegrityError) as error:
            return Response({"detail": str(error) or "Không thể cập nhật tài khoản."}, status=400)

        return Response(_staff_item(account))

