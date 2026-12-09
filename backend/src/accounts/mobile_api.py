from django.db.models import Q
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from src.accounts.permissions import IsPatientSession
from src.appointments.booking_config import booking_window
from src.appointments.presenters import appointment_payload
from src.appointments.models import (
    APPOINTMENT_PENDING,
    LichHen,
)
from src.medical_records.models import KetQuaKham, SinhHieu
from src.patients.services import get_patient_for_account


def _patient_summary(patient):
    return {
        "patientId": patient.MaBenhNhan,
        "name": patient.HoTen,
        "phone": patient.SoDienThoai,
        "email": patient.Email,
        "dob": patient.NgaySinh.strftime("%d/%m/%Y"),
        "gender": "Nam" if patient.GioiTinh == 0 else "Nữ",
    }


class MobilePatientOverviewAPIView(APIView):
    permission_classes = [IsPatientSession]

    def get(self, request):
        patient = get_patient_for_account(request.user.account)

        latest_vital = (
            SinhHieu.objects
            .filter(MaPhienKham__MaBenhNhan=patient)
            .order_by("-ThoiGianDo")
            .first()
        )

        health_metrics = []
        if latest_vital:
            measured_at = timezone.localtime(latest_vital.ThoiGianDo).strftime("%d/%m/%Y")
            health_metrics = [
                {
                    "label": "Huyết áp",
                    "value": f"{latest_vital.HuyetApTamThu}/{latest_vital.HuyetApTamTruong}",
                    "unit": "mmHg",
                    "icon": "activity",
                    "note": f"Cập nhật {measured_at}",
                    "color": "#E8F3FB",
                    "ink": "#197BB8",
                },
                {
                    "label": "Nhịp tim",
                    "value": latest_vital.NhipTim,
                    "unit": "bpm",
                    "icon": "heart-pulse",
                    "note": f"Cập nhật {measured_at}",
                    "color": "#FCEEF1",
                    "ink": "#D16C83",
                },
                {
                    "label": "Nhiệt độ",
                    "value": latest_vital.NhietDo,
                    "unit": "°C",
                    "icon": "thermometer",
                    "note": f"Cập nhật {measured_at}",
                    "color": "#FFF2E8",
                    "ink": "#D27A36",
                },
                {
                    "label": "SpO₂",
                    "value": latest_vital.SpO2,
                    "unit": "%",
                    "icon": "activity",
                    "note": f"Cập nhật {measured_at}",
                    "color": "#EAF4FA",
                    "ink": "#287FA9",
                },
                {
                    "label": "Cân nặng",
                    "value": latest_vital.CanNang,
                    "unit": "kg",
                    "icon": "weight",
                    "note": f"Cập nhật {measured_at}",
                    "color": "#E7F7F3",
                    "ink": "#169985",
                },
                {
                    "label": "Chiều cao",
                    "value": latest_vital.ChieuCao,
                    "unit": "cm",
                    "icon": "ruler",
                    "note": f"Cập nhật {measured_at}",
                    "color": "#F1EDFC",
                    "ink": "#8370C7",
                },
            ]

        records = []
        results = (
            KetQuaKham.objects
            .filter(MaPhienKham__MaBenhNhan=patient, MaPhienKham__TrangThai=2)
            .select_related(
                "MaPhienKham",
                "MaPhienKham__MaBacSi",
                "MaPhienKham__MaBacSi__MaKhoa",
            )
            .order_by("-NgayLap")
        )
        for result in results:
            visit = result.MaPhienKham
            doctor = visit.MaBacSi
            records.append({
                "id": visit.MaPhienKham,
                "date": timezone.localtime(result.NgayLap).strftime("%d/%m/%Y"),
                "department": doctor.MaKhoa.TenKhoa,
                "exam": result.KetQuaKham,
                "diagnosis": result.ChanDoan,
                "treatment": result.HuongDieuTri,
                "advice": result.LoiDan,
                "summary": " · ".join(
                    value for value in (result.KetQuaKham, result.ChanDoan) if value
                ),
                "doctor": doctor.HoTen,
                "result": "Đã có kết quả",
                "unverifiedDemoData": True,
            })

        today = timezone.localdate()
        _, window_end = booking_window(today)
        appointment = (
            LichHen.objects
            .filter(MaBenhNhan=patient, TrangThai=APPOINTMENT_PENDING)
            .filter(
                Q(MaKhungGio__NgayKham__range=(today, window_end))
                | Q(MaKhungGio__isnull=True, NgayKham__range=(today, window_end))
            )
            .select_related("MaKhungGio__MaBacSi__MaKhoa")
            .order_by("MaKhungGio__NgayKham", "MaKhungGio__GioBatDau", "NgayKham")
            .first()
        )
        next_appointment = None
        if appointment:
            next_appointment = appointment_payload(appointment)

        return Response({
            "patient": {
                **_patient_summary(patient),
                "nextAppointment": next_appointment,
            },
            "healthMetrics": health_metrics,
            "medicalRecords": records,
        })


