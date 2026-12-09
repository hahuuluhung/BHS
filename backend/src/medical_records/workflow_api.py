from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.crypto import get_random_string
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from src.accounts.permissions import (
    IsDoctorSession,
    IsNurseSession,
    IsPatientSession,
    IsReceptionSession,
    IsStaffSession,
)
from src.audit_logs.models import NhatKyHeThong
from src.audit_logs.services import record_request_action
from src.appointments.booking_config import doctors_on_duty
from src.appointments.models import (
    ACTIVE_APPOINTMENT_STATUSES,
    APPOINTMENT_CANCELLED,
    APPOINTMENT_CHECKED_IN,
    APPOINTMENT_PENDING,
    LichHen,
)
from src.medical_records.models import (
    KetQuaKham,
    PhienKham,
    PhieuTuKhai,
    SinhHieu,
)
from src.medical_records.constants import (
    VISIT_CANCELLED,
    VISIT_COMPLETE,
    VISIT_IN_PROGRESS,
    VISIT_WAITING,
)
from src.medical_records.services import create_visit_for_booking, new_clinical_record_code
from src.organization.models import BacSi, DieuDuong, TiepTan
from src.patients.models import BenhNhan
from src.patients.services import create_patient_profile


INTAKE_FIELDS = (
    "TrieuChung",
    "CanNang",
    "ChieuCao",
    "DiUng",
    "ThuocDangSuDung",
)
CONCLUSION_FIELDS = (
    "KetQuaKham",
    "ChanDoan",
    "HuongDieuTri",
    "LoiDan",
)


def _datetime_value(value):
    return timezone.localtime(value).isoformat() if value else None


def _nurse_edit_lock_reason(visit, *, now=None):
    if visit.TrangThai in {VISIT_COMPLETE, VISIT_CANCELLED}:
        return "Phiên khám đã kết thúc hoặc bị hủy; hồ sơ điều dưỡng chỉ còn xem."
    if visit.ThoiGianBatDau is None:
        return "Phiên khám chưa có thời điểm check-in hợp lệ; không thể chỉnh sửa hồ sơ."
    deadline = visit.ThoiGianBatDau + timedelta(hours=24)
    if (now or timezone.now()) >= deadline:
        return "Đã quá 24 giờ kể từ thời điểm check-in; hồ sơ điều dưỡng chỉ còn xem."
    return None


def _queue_ticket():
    return f"TN-{timezone.localtime().strftime('%y%m%d')}-{get_random_string(4, '0123456789')}"


def _denied_response(request, resource, error):
    record_request_action(request, "ACCESS_DENIED", f"{resource}: {error}")
    return Response({"detail": str(error)}, status=status.HTTP_403_FORBIDDEN)


def _staff_profile(account, role):
    model = {"BS": BacSi, "DD": DieuDuong, "TT": TiepTan}.get(role)
    if model is None:
        raise PermissionDenied("Tài khoản chưa có hồ sơ nhân sự hợp lệ.")
    return get_object_or_404(model, MaTaiKhoan=account)


def _patient_payload(patient):
    return {
        "id": patient.MaBenhNhan,
        "name": patient.HoTen,
        "dob": patient.NgaySinh.isoformat() if patient.NgaySinh else "",
        "gender": "Nam" if patient.GioiTinh == 0 else "Nữ" if patient.GioiTinh == 1 else "Khác",
        "cccd": patient.CCCD,
        "phone": patient.SoDienThoai,
        "email": patient.Email,
        "address": patient.DiaChi,
    }


def _intake_payload(intake):
    if intake is None:
        return None
    return {
        "id": intake.MaPhieuTuKhai,
        "sessionId": intake.MaPhienKham_id,
        "symptoms": intake.TrieuChung,
        "weight": intake.CanNang,
        "height": intake.ChieuCao,
        "allergy": intake.DiUng,
        "medication": intake.ThuocDangSuDung,
        "declaredAt": _datetime_value(intake.ThoiGianKhai),
        "confirmed": intake.TrangThaiXacNhan == 1,
    }


def _vitals_payload(vitals, *, include_nurse_note=False):
    if vitals is None:
        return None
    nurse = vitals.MaDieuDuong if vitals.MaDieuDuong_id else None
    if nurse is None:
        attribution = (
            NhatKyHeThong.objects
            .filter(
                HanhDong__in=(
                    f"STAFF:CREATE_VITALS:{vitals.MaPhienKham_id}",
                    f"STAFF:UPDATE_VITALS:{vitals.MaPhienKham_id}",
                ),
            )
            .exclude(MaTaiKhoan__isnull=True)
            .order_by("-ThoiGian", "-MaNhatKy")
            .first()
        )
        if attribution:
            nurse = DieuDuong.objects.filter(MaTaiKhoan_id=attribution.MaTaiKhoan).first()
    payload = {
        "id": vitals.MaSinhHieu,
        "sessionId": vitals.MaPhienKham_id,
        "nurseId": nurse.MaDieuDuong if nurse else vitals.MaDieuDuong_id,
        "nurseName": nurse.HoTen if nurse else None,
        "systolic": vitals.HuyetApTamThu,
        "diastolic": vitals.HuyetApTamTruong,
        "pulse": vitals.NhipTim,
        "temperature": vitals.NhietDo,
        "spo2": vitals.SpO2,
        "weight": vitals.CanNang,
        "height": vitals.ChieuCao,
        "bmi": vitals.BMI,
        "measuredAt": _datetime_value(vitals.ThoiGianDo),
    }
    if include_nurse_note:
        payload["note"] = vitals.GhiChu
    return payload


def _conclusion_payload(conclusion):
    if conclusion is None:
        return None
    created_date = timezone.localtime(conclusion.NgayLap).date()
    return {
        "id": conclusion.MaKetQua,
        "sessionId": conclusion.MaPhienKham_id,
        "exam": conclusion.KetQuaKham,
        "diagnosis": conclusion.ChanDoan,
        "treatment": conclusion.HuongDieuTri,
        "advice": conclusion.LoiDan,
        "createdAt": _datetime_value(conclusion.NgayLap),
        "createdDate": created_date.isoformat(),
        "canEdit": created_date == timezone.localdate(),
        "demoOnly": True,
    }


def _appointment_for_visit(visit):
    if not visit.MaLichHen:
        return None
    return (
        LichHen.objects
        .select_related("MaKhungGio__MaBacSi__MaKhoa")
        .filter(pk=visit.MaLichHen)
        .first()
    )


def _visit_payload(visit):
    appointment = _appointment_for_visit(visit)
    slot = appointment.MaKhungGio if appointment else None
    doctor = visit.MaBacSi
    nurse_edit_deadline = (
        visit.ThoiGianBatDau + timedelta(hours=24)
        if visit.ThoiGianBatDau
        else None
    )
    nurse_edit_lock_reason = _nurse_edit_lock_reason(visit)
    return {
        "id": visit.MaPhienKham,
        "patientId": visit.MaBenhNhan_id,
        "doctorId": doctor.MaBacSi,
        "doctor": doctor.HoTen,
        "department": doctor.MaKhoa.TenKhoa if doctor.MaKhoa_id else "",
        "servicePrice": doctor.MaKhoa.GiaDichVu if doctor.MaKhoa_id else None,
        "receptionistId": visit.MaTiepTan_id,
        "appointmentId": visit.MaLichHen,
        "source": "Lịch hẹn" if visit.MaLichHen else "Tiếp nhận trực tiếp",
        "date": (
            slot.NgayKham.isoformat()
            if slot
            else appointment.NgayKham.isoformat()
            if appointment and appointment.NgayKham
            else ""
        ),
        "time": slot.GioBatDau.strftime("%H:%M") if slot else "",
        "scheduleTime": (
            f"{slot.GioBatDau.strftime('%H:%M')} - {slot.GioKetThuc.strftime('%H:%M')}"
            if slot
            else ""
        ),
        "checkedInAt": (
            _datetime_value(appointment.ThoiGianKham)
            if appointment and appointment.ThoiGianKham
            else None
        ),
        "status": visit.TrangThai,
        "checkedIn": visit.MaTiepTan_id is not None,
        "startAt": _datetime_value(visit.ThoiGianBatDau),
        "endAt": _datetime_value(visit.ThoiGianKetThuc),
        "nurseCanEdit": nurse_edit_lock_reason is None,
        "nurseEditDeadline": _datetime_value(nurse_edit_deadline),
        "nurseEditLockReason": nurse_edit_lock_reason,
    }


def _visit_detail(visit, *, include_history=True, include_nurse_notes=False):
    intake = PhieuTuKhai.objects.filter(MaPhienKham=visit).order_by("-ThoiGianKhai").first()
    vitals = SinhHieu.objects.filter(MaPhienKham=visit).order_by("-ThoiGianDo").first()
    conclusion = KetQuaKham.objects.filter(MaPhienKham=visit).order_by("-NgayLap").first()
    patient = visit.MaBenhNhan
    previous_records = []
    if include_history:
        previous_visits = (
            PhienKham.objects
            .filter(MaBenhNhan=patient, TrangThai=VISIT_COMPLETE)
            .exclude(pk=visit.pk)
            .select_related("MaBacSi", "MaBacSi__MaKhoa")
            .order_by("-ThoiGianKetThuc", "-MaPhienKham")[:3]
        )
        for previous in previous_visits:
            result = KetQuaKham.objects.filter(MaPhienKham=previous).order_by("-NgayLap").first()
            previous_records.append({
                **_visit_payload(previous),
                "conclusion": _conclusion_payload(result),
            })

    return {
        "session": _visit_payload(visit),
        "patient": _patient_payload(patient),
        "intake": _intake_payload(intake),
        "vitals": _vitals_payload(vitals, include_nurse_note=include_nurse_notes),
        "conclusion": _conclusion_payload(conclusion),
        "previousVisits": previous_records,
        "unverifiedDemoData": True,
    }


def _visible_visit(request, session_id):
    visit = get_object_or_404(
        PhienKham.objects.select_related(
            "MaBenhNhan",
            "MaBacSi",
            "MaBacSi__MaKhoa",
            "MaBacSi__MaTaiKhoan",
            "MaTiepTan",
        ),
        pk=session_id,
    )
    account = request.user.account
    if account.MaVaiTro_id == "BS":
        if visit.MaBacSi.MaTaiKhoan_id != account.MaTaiKhoan:
            raise PermissionDenied("Phiên khám không thuộc danh sách được phân công cho tài khoản này.")
        if visit.TrangThai != VISIT_COMPLETE and not SinhHieu.objects.filter(MaPhienKham=visit).exists():
            raise PermissionDenied("Điều dưỡng cần ghi nhận sinh hiệu trước khi bàn giao hồ sơ cho bác sĩ.")
    elif account.MaVaiTro_id == "DD":
        _staff_profile(account, "DD")
        if visit.MaTiepTan_id is None:
            raise PermissionDenied("Phiên khám cần được tiếp nhận trước khi điều dưỡng xử lý.")
    else:
        raise PermissionDenied("Vai trò này không được mở hồ sơ lâm sàng.")
    return visit


def _form_text(data, field_name, model, current=None):
    field = model._meta.get_field(field_name)
    if field_name in data:
        value = data[field_name]
    else:
        value = current if current is not None else (None if field.null else "")
    if value is None:
        if field.null:
            return None
        value = ""
    if not isinstance(value, str):
        value = str(value)
    value = value.strip()
    if field.max_length and len(value) > field.max_length:
        raise ValueError(f"{field.verbose_name} không được vượt quá {field.max_length} ký tự.")
    return value


def _upsert_intake(visit, data, confirmed):
    intake = PhieuTuKhai.objects.filter(MaPhienKham=visit).order_by("-ThoiGianKhai").first()
    values = {
        field: _form_text(data, field, PhieuTuKhai, getattr(intake, field, ""))
        for field in INTAKE_FIELDS
    }
    if intake is None:
        intake = PhieuTuKhai.objects.create(
            MaPhieuTuKhai=new_clinical_record_code(PhieuTuKhai, "PTK"),
            MaPhienKham=visit,
            **values,
            TrangThaiXacNhan=int(confirmed),
        )
    else:
        for field, value in values.items():
            setattr(intake, field, value)
        intake.TrangThaiXacNhan = int(confirmed)
        intake.save()
    return intake


class PatientSessionIntakeAPIView(APIView):
    permission_classes = [IsPatientSession]

    def _get_visit(self, request, session_id):
        patient = get_object_or_404(BenhNhan, MaTaiKhoan=request.user.account)
        visit = get_object_or_404(
            PhienKham.objects.select_related("MaBenhNhan"),
            pk=session_id,
            MaBenhNhan=patient,
        )
        appointment = _appointment_for_visit(visit)
        if (
            appointment is None
            or appointment.TrangThai != APPOINTMENT_PENDING
            or visit.MaTiepTan_id is not None
            or visit.TrangThai != VISIT_WAITING
        ):
            raise PermissionDenied("Phiếu tự khai chỉ được chỉnh sửa trước khi tiếp tân check-in.")
        return visit

    def get(self, request, session_id):
        try:
            visit = self._get_visit(request, session_id)
        except PermissionDenied as error:
            return _denied_response(request, f"patient intake {session_id}", error)
        intake = PhieuTuKhai.objects.filter(MaPhienKham=visit).first()
        return Response({"sessionId": visit.MaPhienKham, "item": _intake_payload(intake)})

    @transaction.atomic
    def put(self, request, session_id):
        try:
            visit = self._get_visit(request, session_id)
        except PermissionDenied as error:
            return _denied_response(request, f"patient intake {session_id}", error)
        try:
            intake = _upsert_intake(visit, request.data, confirmed=False)
        except ValueError as error:
            return Response({"detail": str(error)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"sessionId": visit.MaPhienKham, "item": _intake_payload(intake)})


class StaffPatientDirectoryAPIView(APIView):
    permission_classes = [IsReceptionSession]

    def get(self, request):
        query = str(request.query_params.get("q", "")).strip()
        patients = BenhNhan.objects.all()
        if query:
            patients = patients.filter(
                Q(MaBenhNhan__icontains=query)
                | Q(HoTen__icontains=query)
                | Q(SoDienThoai__icontains=query)
                | Q(CCCD__icontains=query)
            )
        patients = patients.order_by("HoTen")[:100]
        return Response([_patient_payload(patient) for patient in patients])

    @transaction.atomic
    def post(self, request):
        patient_data = request.data.get("patient", request.data)
        try:
            patient = _create_patient(patient_data)
        except ValueError as error:
            return Response({"detail": str(error)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"patient": _patient_payload(patient)}, status=status.HTTP_201_CREATED)


class StaffDoctorDirectoryAPIView(APIView):
    permission_classes = [IsReceptionSession]

    def get(self, request):
        on_duty_doctor_ids = doctors_on_duty()
        doctors = (
            BacSi.objects
            .filter(MaTaiKhoan__TrangThai=1, MaKhoa__TrangThai=1)
            .filter(MaBacSi__in=on_duty_doctor_ids)
            .select_related("MaKhoa")
            .order_by("MaKhoa__TenKhoa", "HoTen")
        )
        return Response([
            {
                "id": doctor.MaBacSi,
                "name": doctor.HoTen,
                "departmentId": doctor.MaKhoa_id,
                "department": doctor.MaKhoa.TenKhoa,
                "servicePrice": doctor.MaKhoa.GiaDichVu,
                "specialty": doctor.ChuyenMon,
                "degree": doctor.HocVi,
            }
            for doctor in doctors
        ])


def _create_patient(data):
    return create_patient_profile(data)


class StaffAppointmentsAPIView(APIView):
    permission_classes = [IsReceptionSession]

    def get(self, request):
        raw_date = request.query_params.get("date")
        try:
            visit_date = date.fromisoformat(raw_date) if raw_date else timezone.localdate()
        except ValueError:
            return Response({"detail": "Ngày không hợp lệ."}, status=status.HTTP_400_BAD_REQUEST)
        appointments = (
            LichHen.objects
            .filter(TrangThai__in=ACTIVE_APPOINTMENT_STATUSES)
            .filter(
                Q(MaKhungGio__NgayKham=visit_date)
                | Q(MaKhungGio__isnull=True, NgayKham=visit_date)
            )
            .select_related(
                "MaBenhNhan",
                "MaKhungGio__MaBacSi",
                "MaKhungGio__MaBacSi__MaKhoa",
            )
            .order_by("MaKhungGio__GioBatDau", "MaLichHen")
        )
        result = []
        for appointment in appointments:
            visit = (
                PhienKham.objects
                .select_related("MaBacSi", "MaBacSi__MaKhoa")
                .filter(MaLichHen=appointment.MaLichHen)
                .first()
            )
            slot = appointment.MaKhungGio
            doctor = visit.MaBacSi if visit else slot.MaBacSi if slot else None
            result.append({
                "id": appointment.MaLichHen,
                "patientId": appointment.MaBenhNhan_id,
                "patient": _patient_payload(appointment.MaBenhNhan),
                "doctorId": doctor.MaBacSi if doctor else None,
                "doctor": doctor.HoTen if doctor else "Chưa xác định",
                "department": doctor.MaKhoa.TenKhoa if doctor and doctor.MaKhoa_id else "",
                "servicePrice": doctor.MaKhoa.GiaDichVu if doctor and doctor.MaKhoa_id else None,
                "date": slot.NgayKham.isoformat() if slot else appointment.NgayKham.isoformat() if appointment.NgayKham else visit_date.isoformat(),
                "time": slot.GioBatDau.strftime("%H:%M") if slot else "",
                "scheduleTime": (
                    f"{slot.GioBatDau.strftime('%H:%M')} - {slot.GioKetThuc.strftime('%H:%M')}"
                    if slot
                    else ""
                ),
                "bookedAt": timezone.localtime(appointment.ThoiGianDat).strftime("%d/%m/%Y %H:%M"),
                "checkedInAt": (
                    timezone.localtime(appointment.ThoiGianKham).strftime("%d/%m/%Y %H:%M")
                    if appointment.ThoiGianKham else None
                ),
                "slotId": appointment.MaKhungGio_id,
                "checkin": "Đã tiếp nhận" if visit and visit.MaTiepTan_id else "Chờ tiếp nhận",
                "canCheckIn": appointment.TrangThai == APPOINTMENT_PENDING and not (
                    visit
                    and (visit.MaTiepTan_id is not None or visit.TrangThai in {VISIT_COMPLETE, VISIT_CANCELLED})
                ),
                "sessionId": visit.MaPhienKham if visit else None,
            })
        return Response(result)


class StaffReceptionSummaryAPIView(APIView):
    permission_classes = [IsReceptionSession]

    def get(self, request):
        receptionist = _staff_profile(request.user.account, "TT")
        today = timezone.localdate()
        appointments = LichHen.objects.filter(
            TrangThai__in=ACTIVE_APPOINTMENT_STATUSES
        ).filter(
            Q(MaKhungGio__NgayKham=today)
            | Q(MaKhungGio__isnull=True, NgayKham=today)
        )
        appointment_ids = appointments.values_list("MaLichHen", flat=True)
        return Response({
            "appointments": appointments.count(),
            "checkedIn": PhienKham.objects.filter(
                MaLichHen__in=appointment_ids,
                MaTiepTan=receptionist,
            ).count(),
            "walkIns": PhienKham.objects.filter(
                MaLichHen__isnull=True,
                MaTiepTan=receptionist,
                ThoiGianBatDau__date=today,
            ).count(),
        })


class StaffAppointmentCheckInAPIView(APIView):
    permission_classes = [IsReceptionSession]

    @transaction.atomic
    def post(self, request, appointment_id):
        booking = get_object_or_404(
            LichHen.objects.select_for_update(of=("self",)).select_related(
                "MaBenhNhan",
                "MaKhungGio__MaBacSi",
            ),
            pk=appointment_id,
        )
        if booking.TrangThai == APPOINTMENT_CANCELLED:
            return Response({"detail": "Lịch hẹn không còn hiệu lực."}, status=status.HTTP_409_CONFLICT)

        receptionist = _staff_profile(request.user.account, "TT")
        visit = PhienKham.objects.select_for_update().filter(MaLichHen=booking.MaLichHen).first()
        if booking.TrangThai == APPOINTMENT_CHECKED_IN:
            if visit and visit.MaTiepTan_id:
                return Response({
                    "session": _visit_payload(visit),
                    "queueTicket": None,
                    "detail": "Lịch hẹn đã được tiếp nhận.",
                })
            return Response({"detail": "Lịch hẹn không thể check-in ở trạng thái hiện tại."}, status=status.HTTP_409_CONFLICT)
        if booking.TrangThai != APPOINTMENT_PENDING:
            return Response({"detail": "Lịch hẹn không còn hiệu lực."}, status=status.HTTP_409_CONFLICT)
        if visit is None:
            if booking.MaKhungGio_id is None:
                return Response(
                    {"detail": "Lịch hẹn cũ chưa có khung giờ; cần kiểm tra thủ công."},
                    status=status.HTTP_409_CONFLICT,
                )
            visit = create_visit_for_booking(booking)
            if visit is None:
                return Response(
                    {"detail": "Không thể xác định bác sĩ từ khung giờ của lịch hẹn."},
                    status=status.HTTP_409_CONFLICT,
                )
        if visit.TrangThai in {VISIT_COMPLETE, VISIT_CANCELLED}:
            return Response({"detail": "Phiên khám đã kết thúc hoặc bị hủy."}, status=status.HTTP_409_CONFLICT)
        queue_ticket = None
        checked_in_at = visit.ThoiGianBatDau or timezone.now()
        if visit.MaTiepTan_id is None:
            visit.MaTiepTan = receptionist
            checked_in_at = timezone.now()
            visit.ThoiGianBatDau = checked_in_at
            visit.save(update_fields=["MaTiepTan", "ThoiGianBatDau"])
            queue_ticket = _queue_ticket()
        booking.TrangThai = APPOINTMENT_CHECKED_IN
        booking.ThoiGianKham = checked_in_at
        booking.save(update_fields=["TrangThai", "ThoiGianKham"])
        return Response({
            "session": _visit_payload(visit),
            "queueTicket": queue_ticket,
            "detail": "Đã check-in lịch hẹn.",
        })


class StaffWalkInCreateAPIView(APIView):
    permission_classes = [IsReceptionSession]

    @transaction.atomic
    def post(self, request):
        receptionist = _staff_profile(request.user.account, "TT")
        doctor = get_object_or_404(
            BacSi.objects.select_related("MaKhoa"),
            pk=request.data.get("doctorId"),
            MaTaiKhoan__TrangThai=1,
            MaKhoa__TrangThai=1,
        )
        if doctor.MaBacSi not in doctors_on_duty():
            return Response(
                {"detail": "Bác sĩ được chọn hiện không có lịch làm việc. Vui lòng chọn bác sĩ đang trong ca."},
                status=status.HTTP_409_CONFLICT,
            )

        patient_id = str(request.data.get("patientId", "")).strip()
        if patient_id:
            patient = get_object_or_404(BenhNhan, pk=patient_id)
        else:
            patient_data = request.data.get("patient", {})
            required_fields = ("HoTen", "NgaySinh", "GioiTinh", "SoDienThoai", "CCCD", "DiaChi")
            if not isinstance(patient_data, dict) or any(
                patient_data.get(field) is None or not str(patient_data.get(field)).strip()
                for field in required_fields
            ):
                return Response(
                    {"detail": "Vui lòng nhập đầy đủ họ tên, ngày sinh, giới tính, số điện thoại, CCCD và địa chỉ."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            phone = str(patient_data["SoDienThoai"]).strip()
            if len(phone) != 10 or not phone.isdigit():
                return Response(
                    {"detail": "Số điện thoại phải gồm đúng 10 chữ số."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            try:
                patient = _create_patient(patient_data)
            except ValueError as error:
                return Response({"detail": str(error)}, status=status.HTTP_400_BAD_REQUEST)

        now = timezone.now()
        visit = PhienKham.objects.create(
            MaPhienKham=new_clinical_record_code(PhienKham, "PK"),
            MaBenhNhan=patient,
            MaBacSi=doctor,
            MaTiepTan=receptionist,
            MaLichHen=None,
            ThoiGianBatDau=now,
            TrangThai=VISIT_WAITING,
        )
        queue_ticket = _queue_ticket()
        result = {
            "sessionId": visit.MaPhienKham,
            "patientId": patient.MaBenhNhan,
            "patientName": patient.HoTen,
            "doctor": doctor.HoTen,
            "receptionist": receptionist.HoTen,
            "queueTicket": queue_ticket,
            "session": _visit_payload(visit),
        }
        return Response(result, status=status.HTTP_201_CREATED)


class StaffSessionQueueAPIView(APIView):
    permission_classes = [IsStaffSession]

    def get(self, request):
        account = request.user.account
        visits = PhienKham.objects.exclude(TrangThai=VISIT_CANCELLED).select_related(
            "MaBenhNhan", "MaBacSi", "MaBacSi__MaKhoa", "MaTiepTan"
        )
        if account.MaVaiTro_id == "BS":
            visits = visits.filter(MaBacSi__MaTaiKhoan=account)
        elif account.MaVaiTro_id == "DD":
            _staff_profile(account, "DD")
            visits = visits.filter(MaTiepTan__isnull=False)
        else:
            error = PermissionDenied("Vai trò này không có bàn làm việc lâm sàng.")
            return _denied_response(request, "staff session queue", error)
        visits = visits.order_by("ThoiGianBatDau", "MaPhienKham")
        return Response([
            _visit_detail(
                visit,
                include_history=account.MaVaiTro_id == "BS",
                include_nurse_notes=account.MaVaiTro_id in {"BS", "DD"},
            )
            for visit in visits
        ])


class StaffSessionDetailAPIView(APIView):
    permission_classes = [IsStaffSession]

    def get(self, request, session_id):
        try:
            visit = _visible_visit(request, session_id)
        except PermissionDenied as error:
            return _denied_response(request, f"clinical session {session_id}", error)
        account_role = request.user.account.MaVaiTro_id
        return Response(_visit_detail(
            visit,
            include_history=account_role == "BS",
            include_nurse_notes=account_role in {"BS", "DD"},
        ))


class StaffSessionIntakeAPIView(APIView):
    permission_classes = [IsNurseSession]

    @transaction.atomic
    def put(self, request, session_id):
        try:
            visit = _visible_visit(request, session_id)
        except PermissionDenied as error:
            return _denied_response(request, f"clinical session intake {session_id}", error)
        lock_reason = _nurse_edit_lock_reason(visit)
        if lock_reason:
            return Response({"detail": lock_reason}, status=status.HTTP_409_CONFLICT)
        try:
            intake = _upsert_intake(visit, request.data, confirmed=request.data.get("confirm") is True)
        except ValueError as error:
            return Response({"detail": str(error)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"item": _intake_payload(intake)})


def _decimal_field(data, key, *, minimum=None, maximum=None):
    try:
        value = Decimal(str(data.get(key, "")).strip())
    except (InvalidOperation, ValueError):
        raise ValueError(f"Vui lòng nhập số hợp lệ cho {key}.")
    if not value.is_finite() or (minimum is not None and value < minimum):
        raise ValueError(f"Giá trị {key} không hợp lệ.")
    if maximum is not None and value > maximum:
        raise ValueError(f"Giá trị {key} không hợp lệ.")
    return value


class StaffSessionVitalsAPIView(APIView):
    permission_classes = [IsNurseSession]

    @transaction.atomic
    def put(self, request, session_id):
        try:
            visit = _visible_visit(request, session_id)
        except PermissionDenied as error:
            return _denied_response(request, f"clinical session vitals {session_id}", error)
        lock_reason = _nurse_edit_lock_reason(visit)
        if lock_reason:
            return Response({"detail": lock_reason}, status=status.HTTP_409_CONFLICT)
        if not PhieuTuKhai.objects.filter(MaPhienKham=visit, TrangThaiXacNhan=1).exists():
            return Response(
                {"detail": "Điều dưỡng cần kiểm tra và xác nhận phiếu tự khai trước khi lưu sinh hiệu."},
                status=status.HTTP_409_CONFLICT,
            )
        record = SinhHieu.objects.filter(MaPhienKham=visit).first()
        try:
            values = {
                "HuyetApTamThu": _decimal_field(request.data, "HuyetApTamThu", minimum=Decimal("1")),
                "HuyetApTamTruong": _decimal_field(request.data, "HuyetApTamTruong", minimum=Decimal("1")),
                "NhipTim": _decimal_field(request.data, "NhipTim", minimum=Decimal("1")),
                "NhietDo": _decimal_field(request.data, "NhietDo", minimum=Decimal("1")),
                "SpO2": _decimal_field(request.data, "SpO2", minimum=Decimal("0"), maximum=Decimal("100")),
                "CanNang": _decimal_field(request.data, "CanNang", minimum=Decimal("0.1")),
                "ChieuCao": _decimal_field(request.data, "ChieuCao", minimum=Decimal("1")),
            }
            nurse_note = _form_text(request.data, "GhiChu", SinhHieu, getattr(record, "GhiChu", ""))
        except ValueError as error:
            return Response({"detail": str(error)}, status=status.HTTP_400_BAD_REQUEST)

        bmi = (values["CanNang"] / ((values["ChieuCao"] / Decimal("100")) ** 2)).quantize(
            Decimal("0.1"), rounding=ROUND_HALF_UP
        )
        nurse = _staff_profile(request.user.account, "DD")
        if record is None:
            record = SinhHieu(
                MaSinhHieu=new_clinical_record_code(SinhHieu, "SH"),
                MaPhienKham=visit,
            )
        for field, value in values.items():
            text = format(value, "f")
            if "." in text:
                text = text.rstrip("0").rstrip(".")
            setattr(record, field, text)
        record.BMI = str(bmi)
        record.GhiChu = nurse_note
        record.MaDieuDuong = nurse
        record.save()
        return Response({"item": _vitals_payload(record, include_nurse_note=True)})


class StaffSessionConclusionAPIView(APIView):
    permission_classes = [IsDoctorSession]

    @transaction.atomic
    def put(self, request, session_id):
        try:
            visit = _visible_visit(request, session_id)
        except PermissionDenied as error:
            return _denied_response(request, f"clinical session conclusion {session_id}", error)
        if visit.TrangThai == VISIT_CANCELLED:
            return Response({"detail": "Phiên khám đã hủy và không thể sửa kết luận."}, status=status.HTTP_409_CONFLICT)
        if visit.ThoiGianBatDau is None:
            return Response({"detail": "Phiên khám cần được check-in trước khi bác sĩ lập kết luận."}, status=status.HTTP_409_CONFLICT)

        conclusion = KetQuaKham.objects.select_for_update().filter(MaPhienKham=visit).order_by("-NgayLap").first()
        was_complete = visit.TrangThai == VISIT_COMPLETE
        if conclusion and timezone.localtime(conclusion.NgayLap).date() != timezone.localdate():
            return Response(
                {"detail": "Chỉ được chỉnh sửa kết luận trong ngày lập kết luận."},
                status=status.HTTP_409_CONFLICT,
            )

        values = {}
        try:
            for field in CONCLUSION_FIELDS:
                values[field] = _form_text(request.data, field, KetQuaKham, getattr(conclusion, field, None))
        except ValueError as error:
            return Response({"detail": str(error)}, status=status.HTTP_400_BAD_REQUEST)
        if not any(values.values()):
            return Response({"detail": "Nhập ít nhất một nội dung kết luận trước khi lưu."}, status=status.HTTP_400_BAD_REQUEST)

        complete = request.data.get("complete") is True
        if complete:
            if not values["KetQuaKham"] or not values["ChanDoan"]:
                return Response({"detail": "Vui lòng nhập kết quả khám và chẩn đoán trước khi hoàn tất phiên khám."}, status=status.HTTP_400_BAD_REQUEST)
            intake = PhieuTuKhai.objects.filter(MaPhienKham=visit, TrangThaiXacNhan=1).exists()
            vitals = SinhHieu.objects.filter(MaPhienKham=visit).exists()
            if not intake or not vitals:
                return Response({"detail": "Cần có phiếu tự khai đã xác nhận và sinh hiệu trước khi hoàn tất."}, status=status.HTTP_409_CONFLICT)

        is_new = conclusion is None
        if conclusion is None:
            conclusion = KetQuaKham.objects.create(
                MaKetQua=new_clinical_record_code(KetQuaKham, "KQ"),
                MaPhienKham=visit,
                **values,
            )
        else:
            for field, value in values.items():
                setattr(conclusion, field, value)
            conclusion.save()

        if complete:
            visit.TrangThai = VISIT_COMPLETE
            update_fields = ["TrangThai"]
            if not was_complete:
                visit.ThoiGianKetThuc = timezone.now()
                update_fields.append("ThoiGianKetThuc")
            visit.save(update_fields=update_fields)
        elif not was_complete:
            visit.TrangThai = VISIT_IN_PROGRESS
            visit.save(update_fields=["TrangThai"])
        return Response({
            "item": _conclusion_payload(conclusion),
            "sessionStatus": visit.TrangThai,
            "unverifiedDemoData": True,
            "notice": "Kết luận là dữ liệu minh họa do người dùng nhập, không phải chẩn đoán y khoa đã xác thực.",
        })