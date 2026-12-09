from datetime import date, time

from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from src.accounts.permissions import IsAdminSession
from src.admin_api_utils import active, new_id, paginated, text
from src.medical_records.models import PhienKham
from src.notifications.models import NOTICE_PUBLISHED, ThongBao
from src.notifications.services import new_notice_id, withdraw_booking_notifications
from src.organization.models import BacSi
from .models import (
    APPOINTMENT_CANCELLED,
    APPOINTMENT_CHECKED_IN,
    APPOINTMENT_PENDING,
    KhungGio,
    LichHen,
    LichLamViec,
)


APPOINTMENT_STATUS_LABELS = {
    APPOINTMENT_PENDING: "Chờ tiếp nhận",
    APPOINTMENT_CHECKED_IN: "Đã check-in",
    APPOINTMENT_CANCELLED: "Đã hủy",
}


def _schedule_item(schedule):
    return {
        "scheduleId": schedule.MaLichLamViec,
        "doctorId": schedule.MaBacSi_id,
        "doctorName": schedule.MaBacSi.HoTen if schedule.MaBacSi else "",
        "weekday": schedule.Thu,
        "startTime": schedule.GioBatDau.strftime("%H:%M"),
        "endTime": schedule.GioKetThuc.strftime("%H:%M"),
        "note": schedule.GhiChu,
        "active": bool(schedule.TrangThai),
    }


def _slot_item(slot):
    return {
        "slotId": slot.MaKhungGio,
        "doctorId": slot.MaBacSi_id,
        "doctorName": slot.MaBacSi.HoTen,
        "date": slot.NgayKham.isoformat(),
        "startTime": slot.GioBatDau.strftime("%H:%M"),
        "endTime": slot.GioKetThuc.strftime("%H:%M"),
        "capacity": slot.SoLuotToiDa,
        "booked": slot.SoLuotDaDat,
        "active": bool(slot.TrangThai),
    }


def _appointment_item(appointment):
    slot = appointment.MaKhungGio
    appointment_date = slot.NgayKham if slot else appointment.NgayKham
    return {
        "appointmentId": appointment.MaLichHen,
        "patientName": appointment.MaBenhNhan.HoTen,
        "patientPhone": appointment.MaBenhNhan.SoDienThoai,
        "doctorName": slot.MaBacSi.HoTen if slot else "",
        "departmentName": slot.MaBacSi.MaKhoa.TenKhoa if slot else "",
        "date": appointment_date.isoformat() if appointment_date else "",
        "startTime": slot.GioBatDau.strftime("%H:%M") if slot else "",
        "endTime": slot.GioKetThuc.strftime("%H:%M") if slot else "",
        "bookedAt": appointment.ThoiGianDat.isoformat(),
        "checkedInAt": appointment.ThoiGianKham.isoformat() if appointment.ThoiGianKham else "",
        "status": appointment.TrangThai,
        "statusLabel": APPOINTMENT_STATUS_LABELS.get(appointment.TrangThai, "Không xác định"),
        "canAdminCancel": appointment.TrangThai == APPOINTMENT_PENDING and slot is not None,
    }


class AdminSchedulesAPIView(APIView):
    permission_classes = [IsAdminSession]

    def get(self, request):
        queryset = LichLamViec.objects.select_related("MaBacSi").order_by("MaBacSi__HoTen", "Thu", "GioBatDau")
        query = request.query_params.get("q", "").strip()
        if query:
            queryset = queryset.filter(Q(MaBacSi__HoTen__icontains=query) | Q(GhiChu__icontains=query))
        return Response(paginated(request, queryset, _schedule_item))

    def post(self, request):
        try:
            doctor = get_object_or_404(BacSi, pk=request.data.get("doctorId"))
            weekday = int(request.data.get("weekday"))
            if weekday not in {1, 2, 3, 4, 5, 6, 7}:
                raise ValueError("Thứ làm việc phải từ 1 đến 7.")
            start_time = time.fromisoformat(text(request.data, "startTime", required=True))
            end_time = time.fromisoformat(text(request.data, "endTime", required=True))
            if end_time <= start_time:
                raise ValueError("Giờ kết thúc phải sau giờ bắt đầu.")
            schedule = LichLamViec.objects.create(
                MaLichLamViec=new_id(LichLamViec, "LLV"),
                MaBacSi=doctor,
                Thu=weekday,
                GioBatDau=start_time,
                GioKetThuc=end_time,
                GhiChu=text(request.data, "note", limit=1000),
                TrangThai=active(request.data),
            )
        except (TypeError, ValueError, IntegrityError) as error:
            return Response({"detail": str(error) or "Thông tin lịch làm việc không hợp lệ."}, status=400)
        return Response(_schedule_item(schedule), status=201)


class AdminScheduleDetailAPIView(APIView):
    permission_classes = [IsAdminSession]

    def patch(self, request, schedule_id):
        schedule = get_object_or_404(LichLamViec.objects.select_related("MaBacSi"), pk=schedule_id)
        try:
            if "doctorId" in request.data:
                schedule.MaBacSi = get_object_or_404(BacSi, pk=request.data["doctorId"])
            if "weekday" in request.data:
                schedule.Thu = int(request.data["weekday"])
                if schedule.Thu not in {1, 2, 3, 4, 5, 6, 7}:
                    raise ValueError("Thứ làm việc phải từ 1 đến 7.")
            if "startTime" in request.data:
                schedule.GioBatDau = time.fromisoformat(str(request.data["startTime"]))
            if "endTime" in request.data:
                schedule.GioKetThuc = time.fromisoformat(str(request.data["endTime"]))
            if schedule.GioKetThuc <= schedule.GioBatDau:
                raise ValueError("Giờ kết thúc phải sau giờ bắt đầu.")
            if "note" in request.data:
                schedule.GhiChu = text(request.data, "note", current=schedule.GhiChu, limit=1000)
            if "active" in request.data:
                schedule.TrangThai = active(request.data, current=schedule.TrangThai)
            schedule.save()
        except (TypeError, ValueError) as error:
            return Response({"detail": str(error) or "Thông tin lịch làm việc không hợp lệ."}, status=400)
        return Response(_schedule_item(schedule))


class AdminSlotsAPIView(APIView):
    permission_classes = [IsAdminSession]

    def get(self, request):
        queryset = KhungGio.objects.select_related("MaBacSi").order_by("-NgayKham", "GioBatDau")
        query = request.query_params.get("q", "").strip()
        if query:
            try:
                query_date = date.fromisoformat(query)
            except ValueError:
                queryset = queryset.filter(MaBacSi__HoTen__icontains=query)
            else:
                queryset = queryset.filter(NgayKham=query_date)
        state = request.query_params.get("active")
        if state in {"0", "1"}:
            queryset = queryset.filter(TrangThai=int(state))
        slot_date = request.query_params.get("date")
        if slot_date:
            try:
                queryset = queryset.filter(NgayKham=date.fromisoformat(slot_date))
            except ValueError:
                return Response({"detail": "Ngày khám không hợp lệ."}, status=400)
        shift = request.query_params.get("shift")
        if shift == "morning":
            queryset = queryset.filter(GioBatDau__lt=time(12, 0))
        elif shift == "afternoon":
            queryset = queryset.filter(GioBatDau__gte=time(12, 0))
        elif shift:
            return Response({"detail": "Ca làm việc không hợp lệ."}, status=400)
        return Response(paginated(request, queryset, _slot_item, page_size=30))

    @transaction.atomic
    def patch(self, request):
        if set(request.data) - {"date", "active"}:
            return Response({"detail": "Chỉ có thể tắt toàn bộ khung giờ của một ngày."}, status=400)
        if request.data.get("active") not in (False, 0, "0"):
            return Response({"detail": "Thao tác hàng loạt chỉ hỗ trợ tắt khung giờ."}, status=400)
        try:
            slot_date = date.fromisoformat(text(request.data, "date", required=True))
        except ValueError:
            return Response({"detail": "Ngày khám không hợp lệ."}, status=400)
        slots = list(KhungGio.objects.filter(NgayKham=slot_date, TrangThai=1))
        for slot in slots:
            slot.TrangThai = 0
            slot.save(update_fields=["TrangThai"])
        updated_count = len(slots)
        return Response({"updated": updated_count, "date": slot_date.isoformat(), "active": False})


class AdminSlotDetailAPIView(APIView):
    permission_classes = [IsAdminSession]

    def patch(self, request, slot_id):
        slot = get_object_or_404(KhungGio.objects.select_related("MaBacSi"), pk=slot_id)
        if set(request.data.keys()) != {"active"}:
            return Response({"detail": "Khung giờ đã tạo chỉ được phép đổi trạng thái."}, status=400)
        try:
            slot.TrangThai = active(request.data, current=slot.TrangThai)
        except ValueError as error:
            return Response({"detail": str(error)}, status=400)
        slot.save(update_fields=["TrangThai"])
        return Response(_slot_item(slot))


class AdminAppointmentsAPIView(APIView):
    permission_classes = [IsAdminSession]

    def get(self, request):
        queryset = LichHen.objects.select_related(
            "MaBenhNhan", "MaKhungGio__MaBacSi__MaKhoa",
        ).order_by("-ThoiGianDat")
        query = request.query_params.get("q", "").strip()
        if query:
            queryset = queryset.filter(
                Q(MaBenhNhan__HoTen__icontains=query)
                | Q(MaBenhNhan__SoDienThoai__icontains=query)
                | Q(MaBenhNhan__CCCD__icontains=query)
                | Q(MaKhungGio__MaBacSi__HoTen__icontains=query)
            )
        state = request.query_params.get("status")
        if state in {"0", "1", "2"}:
            queryset = queryset.filter(TrangThai=int(state))
        return Response(paginated(request, queryset, _appointment_item))


class AdminCancelAppointmentAPIView(APIView):
    permission_classes = [IsAdminSession]

    @transaction.atomic
    def post(self, request, appointment_id):
        if not hasattr(request.data, "get") or set(request.data) != {"reason"}:
            return Response({"detail": "Vui lòng cung cấp lý do hủy lịch."}, status=400)
        reason = request.data.get("reason")
        if not isinstance(reason, str):
            return Response({"detail": "Lý do hủy lịch không hợp lệ."}, status=400)
        reason = reason.strip()
        if not reason or len(reason) > 1000:
            return Response({"detail": "Lý do hủy lịch là bắt buộc và tối đa 1000 ký tự."}, status=400)

        appointment = get_object_or_404(
            LichHen.objects.select_for_update(of=("self",)).select_related(
                "MaBenhNhan",
                "MaKhungGio__MaBacSi",
            ),
            pk=appointment_id,
        )
        if appointment.TrangThai != APPOINTMENT_PENDING:
            return Response({"detail": "Chỉ có thể hủy lịch đang chờ tiếp nhận."}, status=409)
        if appointment.MaKhungGio_id is None:
            return Response({"detail": "Không xác định được bác sĩ phụ trách lịch hẹn này."}, status=409)

        visit = PhienKham.objects.select_for_update().filter(MaLichHen=appointment.MaLichHen).first()
        if visit and (visit.MaTiepTan_id is not None or visit.TrangThai != 0):
            return Response({"detail": "Phiên khám đã được tiếp nhận hoặc xử lý, không thể hủy theo luồng này."}, status=409)

        slot = KhungGio.objects.select_for_update().get(pk=appointment.MaKhungGio_id)
        if slot.SoLuotDaDat > 0:
            slot.SoLuotDaDat -= 1
            slot.save(update_fields=["SoLuotDaDat"])

        appointment.TrangThai = APPOINTMENT_CANCELLED
        appointment.save(update_fields=["TrangThai"])
        withdraw_booking_notifications(appointment)
        if visit:
            visit.TrangThai = 3
            visit.save(update_fields=["TrangThai"])

        notice = ThongBao.objects.create(
            MaThongBao=new_notice_id(),
            MaTaiKhoanQuanTri=request.user.account,
            MaBenhNhan=appointment.MaBenhNhan,
            MaLichHen=appointment,
            TieuDe="Lịch khám đã được hủy",
            NoiDung=(
                f"Lịch hẹn ngày {slot.NgayKham:%d/%m/%Y}, {slot.GioBatDau:%H:%M} - "
                f"{slot.GioKetThuc:%H:%M} với bác sĩ {slot.MaBacSi.HoTen} đã được hủy. "
                f"Lý do: {reason} Vui lòng đặt một ngày khám khác."
            ),
            LoaiThongBao="HUY_LICH",
            TrangThai=NOTICE_PUBLISHED,
        )
        return Response({
            "status": "Đã hủy",
            "detail": "Lịch đã hủy và thông báo kèm lý do đã được gửi cho người bệnh.",
            "noticeId": notice.MaThongBao,
        })