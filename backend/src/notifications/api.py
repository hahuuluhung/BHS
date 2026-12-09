from django.db.models import Q
from rest_framework.response import Response
from rest_framework.views import APIView

from src.accounts.permissions import IsAdminSession, IsPatientSession
from .models import NOTICE_PUBLISHED, ThongBao


def _notice_item(notice):
    appointment = notice.MaLichHen
    slot = appointment.MaKhungGio if appointment else None
    return {
        "id": notice.MaThongBao,
        "title": notice.TieuDe,
        "message": notice.NoiDung,
        "type": notice.LoaiThongBao,
        "createdAt": notice.ThoiGianTao.isoformat(),
        "status": notice.TrangThai,
        "patientName": notice.MaBenhNhan.HoTen if notice.MaBenhNhan_id else "",
        "appointmentDate": slot.NgayKham.isoformat() if slot else "",
        "appointmentTime": f"{slot.GioBatDau:%H:%M} - {slot.GioKetThuc:%H:%M}" if slot else "",
        "doctorName": slot.MaBacSi.HoTen if slot else "",
    }


class AdminAnnouncementsAPIView(APIView):
    permission_classes = [IsAdminSession]

    def get(self, request):
        queryset = ThongBao.objects.select_related(
            "MaTaiKhoanQuanTri",
            "MaBenhNhan",
            "MaLichHen__MaKhungGio__MaBacSi",
        )
        query = request.query_params.get("q", "").strip()
        if query:
            queryset = queryset.filter(Q(TieuDe__icontains=query) | Q(NoiDung__icontains=query))
        try:
            page = max(1, int(request.query_params.get("page", 1)))
            page_size = min(100, max(1, int(request.query_params.get("pageSize", 50))))
        except (TypeError, ValueError):
            page, page_size = 1, 50
        count = queryset.count()
        start = (page - 1) * page_size
        return Response({
            "items": [_notice_item(item) for item in queryset[start:start + page_size]],
            "count": count,
            "page": page,
            "pageSize": page_size,
        })


class PatientAnnouncementsAPIView(APIView):
    permission_classes = [IsPatientSession]

    def get(self, request):
        queryset = ThongBao.objects.filter(
            Q(MaBenhNhan__MaTaiKhoan=request.user.account)
            | Q(MaBenhNhan__isnull=True, MaLichHen__isnull=True),
            TrangThai=NOTICE_PUBLISHED,
        ).select_related("MaLichHen__MaKhungGio__MaBacSi").order_by("-ThoiGianTao")
        return Response([_notice_item(item) for item in queryset])

