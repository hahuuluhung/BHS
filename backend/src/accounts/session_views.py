from uuid import uuid4

from django.contrib.auth.hashers import make_password
from django.db import IntegrityError, transaction
from django.middleware.csrf import get_token
from django.core.exceptions import ObjectDoesNotExist
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from src.audit_logs.context import AuditActor, current_audit_actor
from src.accounts.authentication import (
    HospitalPrincipal,
    SESSION_ACCOUNT_ID_KEY,
    SESSION_ACCOUNT_TYPE_KEY,
    verify_account_password,
)
from src.accounts.password_policy import validate_new_password
from src.accounts.permissions import IsStaffSession
from src.audit_logs.services import record_request_action
from src.accounts.models import TaiKhoanBenhNhan, TaiKhoanNhanSu, TaiKhoanQuanTri
from src.patients.models import BenhNhan
from src.patients.services import create_patient_profile, validate_patient_data


def _patient_item(account):
    patient = get_object_or_404(BenhNhan, MaTaiKhoan=account)
    return {
        "MaTaiKhoan": account.MaTaiKhoan,
        "TenDangNhap": account.TenDangNhap,
        "benhnhan": {
            "MaBenhNhan": patient.MaBenhNhan,
            "HoTen": patient.HoTen,
            "NgaySinh": patient.NgaySinh.isoformat(),
            "GioiTinh": patient.GioiTinh,
            "CCCD": patient.CCCD,
            "SoDienThoai": patient.SoDienThoai,
            "DiaChi": patient.DiaChi,
            "Email": patient.Email,
        },
    }


def _patient_summary(account):
    patient = get_object_or_404(BenhNhan, MaTaiKhoan=account)
    return {
        "patientId": patient.MaBenhNhan,
        "name": patient.HoTen,
        "phone": patient.SoDienThoai,
        "email": patient.Email,
        "dob": patient.NgaySinh.strftime("%d/%m/%Y"),
        "gender": "Nam" if patient.GioiTinh == 0 else "Nữ",
    }


def _staff_profile(account, role_code):
    profile_key = {
        "BS": "bacsi",
        "DD": "dieuduong",
        "TT": "tieptan",
    }.get(role_code)
    if not profile_key:
        return None, None

    try:
        profile = getattr(account, profile_key)
    except (AttributeError, ObjectDoesNotExist):
        return profile_key, None

    profile_data = {
        "NgayVaoLam": profile.NgayVaoLam.isoformat() if profile.NgayVaoLam else None,
        "HoTen": profile.HoTen,
        "Email": profile.Email,
        "SoDienThoai": profile.SoDienThoai,
    }
    profile_id_key = {"BS": "MaBacSi", "DD": "MaDieuDuong", "TT": "MaTiepTan"}.get(role_code)
    if profile_id_key:
        profile_data[profile_id_key] = getattr(profile, profile_id_key)
    if hasattr(profile, "MaKhoa_id"):
        department = getattr(profile, "MaKhoa", None)
        profile_data["MaKhoa"] = (
            {"MaKhoa": department.MaKhoa, "TenKhoa": department.TenKhoa}
            if department
            else None
        )
    if role_code == "BS":
        profile_data.update({
            "ChuyenMon": profile.ChuyenMon,
            "HocVi": profile.HocVi,
            "SoChungChi": profile.SoChungChi,
        })
    return profile_key, profile_data


def _staff_item(account):
    role_code = account.MaVaiTro_id or ""
    profile_key, profile_data = _staff_profile(account, role_code)
    item = {
        "MaTaiKhoan": account.MaTaiKhoan,
        "TenDangNhap": account.TenDangNhap,
        "MaVaiTro": role_code,
    }
    if profile_key:
        item[profile_key] = profile_data
    return item


def _admin_item(account):
    return {
        "MaTaiKhoan": account.MaTaiKhoan,
        "TenDangNhap": account.TenDangNhap,
        "HoTen": account.HoTen,
        "Email": account.Email,
        "SoDienThoai": account.SoDienThoai,
    }


def _login_patient(request, username, password, mobile=False):
    if not username or not isinstance(password, str) or not password:
        return Response(
            {"detail": "Vui lòng nhập tên đăng nhập và mật khẩu."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    account = TaiKhoanBenhNhan.objects.filter(
        TenDangNhap=username.strip(),
        TrangThai=1,
    ).first()
    if account is None or not verify_account_password(account, password):
        record_request_action(request, "LOGIN_FAILED", "Patient sign-in failed.")
        return Response(
            {"detail": "Tên đăng nhập hoặc mật khẩu không đúng."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    patient = BenhNhan.objects.filter(MaTaiKhoan=account).first()
    if patient is None:
        return Response(
            {"detail": "Tài khoản chưa được liên kết với hồ sơ người bệnh."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    request.session.cycle_key()
    request.session[SESSION_ACCOUNT_TYPE_KEY] = "patient"
    request.session[SESSION_ACCOUNT_ID_KEY] = account.MaTaiKhoan
    if mobile:
        return Response({"patient": _patient_summary(account)})
    return Response({"item": _patient_item(account)})


def _enforce_login_csrf(request):
    SessionAuthentication().enforce_csrf(request._request)


class CsrfTokenAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"csrfToken": get_token(request._request)})


class PatientSessionLoginAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        _enforce_login_csrf(request)
        return _login_patient(
            request,
            request.data.get("TenDangNhap", ""),
            request.data.get("MatKhau", ""),
        )


class PatientRegistrationAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        _enforce_login_csrf(request)
        username = str(request.data.get("username", "")).strip()
        password = request.data.get("password", "")
        patient_data = request.data.get("patient", {})
        if not username or len(username) > 20:
            return Response(
                {"detail": "Tên đăng nhập phải có từ 1 đến 20 ký tự."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            validate_new_password(password)
        except ValueError as error:
            return Response(
                {"detail": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            patient_data = validate_patient_data(patient_data, require_email_address=True)
        except ValueError as error:
            return Response({"detail": str(error)}, status=status.HTTP_400_BAD_REQUEST)

        if TaiKhoanBenhNhan.objects.filter(TenDangNhap=username).exists():
            return Response(
                {"detail": "Tên đăng nhập đã được sử dụng."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        patient = BenhNhan.objects.select_for_update().filter(CCCD=patient_data["CCCD"]).first()
        if patient and patient.MaTaiKhoan_id:
            return Response(
                {"detail": "CCCD này đã được liên kết với tài khoản. Vui lòng đăng nhập hoặc liên hệ tiếp tân."},
                status=status.HTTP_409_CONFLICT,
            )
        if (
            patient is None
            and patient_data["SoDienThoai"]
            and BenhNhan.objects.filter(SoDienThoai=patient_data["SoDienThoai"]).exists()
        ):
            return Response(
                {"detail": "Số điện thoại đã được dùng trong hồ sơ khác."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            with transaction.atomic():
                account_id = f"TK{uuid4().hex[:8].upper()}"
                current_audit_actor.set(AuditActor(account_id, "patient"))
                account = TaiKhoanBenhNhan.objects.create(
                    MaTaiKhoan=account_id,
                    TenDangNhap=username,
                    MatKhau=make_password(password),
                    TrangThai=1,
                )
                if patient:
                    patient.MaTaiKhoan = account
                    patient.save(update_fields=["MaTaiKhoan"])
                    linked_existing_profile = True
                else:
                    patient = create_patient_profile(patient_data, account=account)
                    linked_existing_profile = False
        except IntegrityError:
            return Response(
                {"detail": "Tên đăng nhập hoặc thông tin hồ sơ đã được đăng ký. Vui lòng thử lại."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except ValueError as error:
            return Response({"detail": str(error)}, status=status.HTTP_400_BAD_REQUEST)

        request.session.cycle_key()
        request.session[SESSION_ACCOUNT_TYPE_KEY] = "patient"
        request.session[SESSION_ACCOUNT_ID_KEY] = account.MaTaiKhoan
        return Response(
            {"item": _patient_item(account), "linkedExistingProfile": linked_existing_profile},
            status=status.HTTP_201_CREATED,
        )


class MobilePatientLoginAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        _enforce_login_csrf(request)
        return _login_patient(
            request,
            request.data.get("username", ""),
            request.data.get("password", ""),
            mobile=True,
        )


class StaffSessionLoginAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        _enforce_login_csrf(request)
        username = str(request.data.get("TenDangNhap", "")).strip()
        password = request.data.get("MatKhau", "")
        if not username or not isinstance(password, str) or not password:
            return Response(
                {"detail": "Vui lòng nhập tên đăng nhập và mật khẩu."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        account = TaiKhoanNhanSu.objects.select_related("MaVaiTro").filter(
            TenDangNhap=username,
            TrangThai=1,
        ).first()
        if account is None or not verify_account_password(account, password):
            record_request_action(request, "LOGIN_FAILED", "Staff sign-in failed.")
            return Response(
                {"detail": "Tên đăng nhập hoặc mật khẩu không đúng."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if account.MaVaiTro_id not in {"BS", "DD", "TT"}:
            return Response(
                {"detail": "Vai trò nhân sự chưa được hỗ trợ."},
                status=status.HTTP_403_FORBIDDEN,
            )

        request.session.cycle_key()
        request.session[SESSION_ACCOUNT_TYPE_KEY] = "staff"
        request.session[SESSION_ACCOUNT_ID_KEY] = account.MaTaiKhoan
        return Response({"item": _staff_item(account)})


class AdminSessionLoginAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        _enforce_login_csrf(request)
        username = str(request.data.get("TenDangNhap", "")).strip()
        password = request.data.get("MatKhau", "")
        if not username or not isinstance(password, str) or not password:
            return Response(
                {"detail": "Vui lòng nhập tên đăng nhập và mật khẩu."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        account = TaiKhoanQuanTri.objects.filter(
            TenDangNhap=username,
            TrangThai=1,
        ).first()
        if account is None or not verify_account_password(account, password):
            record_request_action(request, "LOGIN_FAILED", "Administrator sign-in failed.")
            return Response(
                {"detail": "Tên đăng nhập hoặc mật khẩu không đúng."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        request.session.cycle_key()
        request.session[SESSION_ACCOUNT_TYPE_KEY] = "admin"
        request.session[SESSION_ACCOUNT_ID_KEY] = account.MaTaiKhoan
        request.user = HospitalPrincipal(account, "admin")
        record_request_action(request, "ADMIN_LOGIN", "Administrator signed in.")
        return Response({"item": _admin_item(account)})


class StaffDirectoryAPIView(APIView):
    permission_classes = [IsStaffSession]

    def get(self, request):
        accounts = (
            TaiKhoanNhanSu.objects
            .filter(TrangThai=1)
            .select_related(
                "MaVaiTro",
                "bacsi__MaKhoa",
                "dieuduong__MaKhoa",
                "tieptan",
            )
            .order_by("MaTaiKhoan")
        )
        return Response([_staff_item(account) for account in accounts])


class AuthProfileAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        account_type = request.user.account_type
        if account_type == "patient":
            return Response(_patient_item(request.user.account))
        if account_type == "staff":
            return Response(_staff_item(request.user.account))
        return Response(
            {"detail": "Chức năng này chỉ dành cho người bệnh và nhân sự."},
            status=status.HTTP_403_FORBIDDEN,
        )

    @transaction.atomic
    def patch(self, request):
        if request.user.account_type != "patient":
            return Response(
                {"detail": "Chỉ người bệnh được chỉnh sửa hồ sơ cá nhân."},
                status=status.HTTP_403_FORBIDDEN,
            )

        patient = get_object_or_404(
            BenhNhan.objects.select_for_update(),
            MaTaiKhoan=request.user.account,
        )
        try:
            patient_data = validate_patient_data(request.data, require_email_address=True)
        except ValueError as error:
            return Response({"detail": str(error)}, status=status.HTTP_400_BAD_REQUEST)

        other_patients = BenhNhan.objects.exclude(pk=patient.pk)
        if other_patients.filter(CCCD=patient_data["CCCD"]).exists():
            return Response(
                {"detail": "Số CCCD đã được sử dụng trong hồ sơ khác."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if patient_data["SoDienThoai"] and other_patients.filter(
            SoDienThoai=patient_data["SoDienThoai"]
        ).exists():
            return Response(
                {"detail": "Số điện thoại đã được sử dụng trong hồ sơ khác."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        for field, value in patient_data.items():
            setattr(patient, field, value)
        patient.save(update_fields=list(patient_data))
        record_request_action(request, "PATIENT_PROFILE_UPDATED", "Patient updated their own profile.")
        return Response(_patient_item(request.user.account))


class ChangePasswordAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if request.user.account_type not in {"patient", "staff"}:
            return Response(
                {"detail": "Chức năng này chỉ dành cho người bệnh và nhân sự."},
                status=status.HTTP_403_FORBIDDEN,
            )

        account = request.user.account
        current_password = request.data.get("currentPassword", "")
        new_password = request.data.get("newPassword", "")
        confirm_password = request.data.get("confirmPassword", "")
        if not isinstance(current_password, str) or not current_password:
            return Response(
                {"detail": "Vui lòng nhập mật khẩu hiện tại."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            validate_new_password(new_password, label="Mật khẩu mới")
        except ValueError as error:
            return Response(
                {"detail": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if new_password != confirm_password:
            return Response(
                {"detail": "Mật khẩu xác nhận không khớp."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not verify_account_password(account, current_password):
            return Response(
                {"detail": "Mật khẩu hiện tại không đúng."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        account.MatKhau = make_password(new_password)
        account.save(update_fields=["MatKhau"])
        record_request_action(request, "PASSWORD_CHANGED", "Account password changed.")
        return Response({"detail": "Đổi mật khẩu thành công."})


class AuthSessionAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.account_type == "patient":
            return Response({
                "userType": "patient",
                "item": _patient_item(request.user.account),
                "patient": _patient_summary(request.user.account),
            })
        if request.user.account_type == "admin":
            return Response({
                "userType": "admin",
                "item": _admin_item(request.user.account),
            })
        return Response({
            "userType": "staff",
            "item": _staff_item(request.user.account),
        })


class AuthLogoutAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        record_request_action(request, "LOGOUT", "User signed out.")
        request.session.flush()
        return Response({"detail": "Đã đăng xuất."})