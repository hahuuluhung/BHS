from collections import defaultdict
from datetime import date, datetime, time, timedelta
from uuid import uuid4

from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from src.accounts.permissions import IsPatientSession
from src.medical_records.models import PhienKham
from src.medical_records.services import create_visit_for_booking
from src.notifications.services import create_booking_notification, withdraw_booking_notifications
from src.patients.services import get_patient_for_account
from .presenters import appointment_payload

from .booking_config import (
    WEEKDAY_LABELS,
    booking_window,
    weekday_code_for_date,
)
from .models import (
    APPOINTMENT_CANCELLED,
    APPOINTMENT_PENDING,
    KhungGio,
    LichHen,
    LichLamViec,
)


class MobilePatientAppointmentOptionsAPIView(APIView):
    """
    Return active doctor schedules and their configured appointment slots.
    Slot windows and per-slot capacity are maintained in KhungGio records.
    """
    permission_classes = [IsPatientSession]

    def get(self, request):
        today = timezone.localdate()
        _, last_day = booking_window(today)
        now = timezone.localtime(timezone.now())
        weekly_schedules = {
            (
                schedule.MaBacSi_id,
                schedule.Thu,
                schedule.GioBatDau,
                schedule.GioKetThuc,
            ): schedule
            for schedule in LichLamViec.objects.filter(
                TrangThai=1,
                MaBacSi__MaKhoa__TrangThai=1,
                GioKetThuc__gt=F("GioBatDau"),
            ).select_related("MaBacSi", "MaBacSi__MaKhoa")
        }
        slots_by_doctor_date_shift = defaultdict(list)
        slots = KhungGio.objects.filter(
            NgayKham__range=(today, last_day),
            TrangThai=1,
            MaBacSi__MaTaiKhoan__TrangThai=1,
            MaBacSi__MaKhoa__TrangThai=1,
        ).select_related("MaBacSi", "MaBacSi__MaKhoa").order_by(
            "MaBacSi__MaKhoa__TenKhoa",
            "MaBacSi__HoTen",
            "NgayKham",
            "GioBatDau",
        )
        for slot in slots:
            shift = "morning" if slot.GioBatDau < time(12, 0) else "afternoon"
            slots_by_doctor_date_shift[(slot.MaBacSi_id, slot.NgayKham, shift)].append(slot)

        grouped_schedules = {}
        for (doctor_id, visit_date, shift), date_slots in slots_by_doctor_date_shift.items():
            date_slots.sort(key=lambda slot: slot.GioBatDau)
            runs = []
            current_run = []
            for slot in date_slots:
                if current_run and slot.GioBatDau != current_run[-1].GioKetThuc:
                    runs.append(current_run)
                    current_run = []
                current_run.append(slot)
            if current_run:
                runs.append(current_run)

            weekday = weekday_code_for_date(visit_date)
            doctor = date_slots[0].MaBacSi
            for run in runs:
                start_time = run[0].GioBatDau
                end_time = run[-1].GioKetThuc
                key = (doctor_id, weekday, start_time, end_time)
                group = grouped_schedules.setdefault(key, {
                    "doctor": doctor,
                    "shift": shift,
                    "dates": [],
                })
                slot_rows = []
                for slot in run:
                    start_label = slot.GioBatDau.strftime("%H:%M")
                    end_label = slot.GioKetThuc.strftime("%H:%M")
                    slot_start = datetime.combine(visit_date, slot.GioBatDau)
                    is_future = slot_start > now.replace(tzinfo=None)
                    remaining = max(slot.SoLuotToiDa - slot.SoLuotDaDat, 0) if is_future else 0
                    slot_rows.append({
                        "id": slot.MaKhungGio,
                        "startTime": start_label,
                        "endTime": end_label,
                        "label": f"{start_label} - {end_label}",
                        "available": remaining > 0,
                        "remaining": remaining,
                    })

                group["dates"].append({
                    "date": visit_date.isoformat(),
                    "label": visit_date.strftime("%d/%m"),
                    "year": visit_date.strftime("%Y"),
                    "weekday": WEEKDAY_LABELS[weekday],
                    "remaining": sum(slot["remaining"] for slot in slot_rows),
                    "available": any(slot["available"] for slot in slot_rows),
                    "availableSlots": slot_rows,
                })

        result = []
        for (doctor_id, weekday, start_time, end_time), group in grouped_schedules.items():
            doctor = group["doctor"]
            department = doctor.MaKhoa
            schedule = weekly_schedules.get((doctor_id, weekday, start_time, end_time))
            shift_note = "Ca sáng" if group["shift"] == "morning" else "Ca chiều"
            result.append({
                "id": schedule.MaLichLamViec if schedule else (
                    f"{doctor_id}-{weekday}-{start_time:%H%M}-{end_time:%H%M}"
                ),
                "doctorId": doctor.MaBacSi,
                "doctor": doctor.HoTen,
                "doctorImage": (
                    request.build_absolute_uri(doctor.Hinh)
                    if doctor.Hinh and doctor.Hinh.startswith("/")
                    else doctor.Hinh or ""
                ),
                "degree": doctor.HocVi,
                "specialty": doctor.ChuyenMon,
                "departmentId": department.MaKhoa,
                "department": department.TenKhoa,
                "servicePrice": department.GiaDichVu,
                "weekday": WEEKDAY_LABELS[weekday],
                "startTime": start_time.strftime("%H:%M"),
                "endTime": end_time.strftime("%H:%M"),
                "note": schedule.GhiChu if schedule else shift_note,
                "availableDates": sorted(group["dates"], key=lambda item: item["date"]),
            })

        result.sort(key=lambda item: (
            item["department"],
            item["doctor"],
            list(WEEKDAY_LABELS.values()).index(item["weekday"]),
            item["startTime"],
        ))

        return Response({
            "schedules": result,
        })


class MobilePatientAppointmentsAPIView(APIView):
    permission_classes = [IsPatientSession]

    def get(self, request):
        patient = get_patient_for_account(request.user.account)
        bookings = (
            LichHen.objects
            .filter(MaBenhNhan=patient)
            .select_related("MaKhungGio__MaBacSi__MaKhoa")
            .order_by("-ThoiGianDat")
        )
        return Response([appointment_payload(item) for item in bookings])

    @transaction.atomic
    def post(self, request):
        slot_id = str(request.data.get("slotId", "")).strip()
        raw_date = request.data.get("date")

        if not slot_id or not raw_date:
            return Response(
                {"detail": "Vui lòng chọn khung giờ và ngày khám."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            visit_date = date.fromisoformat(str(raw_date))
        except (TypeError, ValueError):
            return Response(
                {"detail": "Ngày khám không hợp lệ."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        today = timezone.localdate()
        if visit_date < today:
            return Response(
                {"detail": "Không thể đặt lịch vào ngày đã qua."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if visit_date > booking_window(today)[1]:
            return Response(
                {"detail": "Hiện tại chỉ mở lịch đặt khám trong tháng này và hai tháng tiếp theo."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            selected_slot = (
                KhungGio.objects
                .select_for_update(of=("self",))
                .select_related("MaBacSi", "MaBacSi__MaKhoa")
                .get(
                    pk=slot_id,
                    TrangThai=1,
                    MaBacSi__MaKhoa__TrangThai=1,
                    MaBacSi__MaTaiKhoan__TrangThai=1,
                    NgayKham=visit_date,
                )
            )
        except KhungGio.DoesNotExist:
            return Response(
                {"detail": "Khung giờ không tồn tại hoặc hiện không hoạt động."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if selected_slot.GioKetThuc <= selected_slot.GioBatDau:
            return Response(
                {"detail": "Khung giờ đã chọn không hợp lệ. Vui lòng chọn khung giờ khác."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        visit_datetime = timezone.make_aware(
            datetime.combine(visit_date, selected_slot.GioBatDau),
            timezone.get_current_timezone(),
        )
        if visit_datetime <= timezone.now():
            return Response(
                {"detail": "Giờ khám đã chọn phải nằm trong tương lai."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if selected_slot.SoLuotToiDa <= 0 or selected_slot.SoLuotDaDat >= selected_slot.SoLuotToiDa:
            return Response(
                {
                    "detail": (
                        f"Khung giờ này đã đủ {selected_slot.SoLuotToiDa} lượt. "
                        "Vui lòng chọn khung giờ khác."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        patient = get_patient_for_account(request.user.account)
        appointment_id = None
        for _ in range(5):
            candidate = f"LH{uuid4().hex[:8].upper()}"
            if not LichHen.objects.filter(pk=candidate).exists():
                appointment_id = candidate
                break

        if appointment_id is None:
            return Response(
                {"detail": "Không thể tạo mã phiếu khám. Vui lòng thử lại."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        booking = LichHen.objects.create(
            MaLichHen=appointment_id,
            MaBenhNhan=patient,
            MaKhungGio=selected_slot,
            ThoiGianKham=None,
            TrangThai=APPOINTMENT_PENDING,
        )
        selected_slot.SoLuotDaDat += 1
        selected_slot.save(update_fields=["SoLuotDaDat"])
        create_visit_for_booking(booking)
        create_booking_notification(booking)
        return Response(
            appointment_payload(booking),
            status=status.HTTP_201_CREATED,
        )


class MobilePatientCancelAppointmentAPIView(APIView):
    """Cancel a patient's own appointment within 24 hours of registration."""
    permission_classes = [IsPatientSession]

    @transaction.atomic
    def delete(self, request, appointment_id):
        patient = get_patient_for_account(request.user.account)
        booking = get_object_or_404(
            LichHen.objects.select_for_update(),
            MaLichHen=appointment_id,
            MaBenhNhan=patient,
        )

        if booking.TrangThai == APPOINTMENT_CANCELLED:
            return Response(
                {"detail": "Lịch hẹn này đã được hủy trước đó."},
                status=status.HTTP_409_CONFLICT,
            )

        if booking.TrangThai != APPOINTMENT_PENDING:
            return Response(
                {"detail": "Lịch hẹn này không còn ở trạng thái có thể hủy."},
                status=status.HTTP_409_CONFLICT,
            )

        now = timezone.now()
        if now > booking.ThoiGianDat + timedelta(hours=24):
            return Response(
                {"detail": "Đã quá 24 giờ kể từ lúc đăng ký. Bạn không thể tự hủy lịch hẹn này."},
                status=status.HTTP_403_FORBIDDEN,
            )

        slot = booking.MaKhungGio
        scheduled_datetime = booking.ThoiGianKham
        if scheduled_datetime is None and slot:
            scheduled_datetime = timezone.make_aware(
                datetime.combine(slot.NgayKham, slot.GioBatDau),
                timezone.get_current_timezone(),
            )
        if scheduled_datetime and scheduled_datetime <= now:
            return Response(
                {"detail": "Không thể hủy lịch hẹn đã đến hoặc đã qua giờ khám."},
                status=status.HTTP_409_CONFLICT,
            )

        visit = PhienKham.objects.select_for_update().filter(MaLichHen=booking.MaLichHen).first()
        if visit and (visit.MaTiepTan_id is not None or visit.TrangThai != 0):
            return Response(
                {"detail": "Lịch hẹn đã được tiếp nhận hoặc xử lý nên không thể tự hủy."},
                status=status.HTTP_409_CONFLICT,
            )

        # Keep the appointment row for history and any future audit trail.
        # Release the date-specific slot capacity in the same transaction.
        if booking.MaKhungGio_id:
            slot = KhungGio.objects.select_for_update().filter(pk=booking.MaKhungGio_id).first()
            if slot and slot.SoLuotDaDat > 0:
                slot.SoLuotDaDat -= 1
                slot.save(update_fields=["SoLuotDaDat"])
        booking.TrangThai = APPOINTMENT_CANCELLED
        booking.save(update_fields=["TrangThai"])
        withdraw_booking_notifications(booking)
        if visit:
            visit.TrangThai = 3
            visit.save(update_fields=["TrangThai"])

        return Response({
            "id": booking.MaLichHen,
            "status": "Đã hủy",
            "detail": "Lịch hẹn đã được hủy thành công.",
        })

