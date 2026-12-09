from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from src.accounts.permissions import IsAdminSession
from src.admin_api_utils import active, paginated
from .models import BenhNhan


def _patient_item(patient):
    account = patient.MaTaiKhoan
    return {
        "patientId": patient.MaBenhNhan,
        "name": patient.HoTen,
        "dob": patient.NgaySinh.isoformat(),
        "gender": patient.GioiTinh,
        "cccd": patient.CCCD,
        "phone": patient.SoDienThoai,
        "address": patient.DiaChi,
        "email": patient.Email,
        "username": account.TenDangNhap if account else "",
        "accountActive": bool(account.TrangThai) if account else None,
    }


class AdminPatientsAPIView(APIView):
    permission_classes = [IsAdminSession]

    def get(self, request):
        queryset = BenhNhan.objects.select_related("MaTaiKhoan").order_by("HoTen")
        query = request.query_params.get("q", "").strip()
        if query:
            queryset = queryset.filter(
                Q(HoTen__icontains=query)
                | Q(CCCD__icontains=query)
                | Q(SoDienThoai__icontains=query)
                | Q(Email__icontains=query)
                | Q(MaTaiKhoan__TenDangNhap__icontains=query)
            )
        return Response(paginated(request, queryset, _patient_item))


class AdminPatientDetailAPIView(APIView):
    permission_classes = [IsAdminSession]

    @transaction.atomic
    def patch(self, request, patient_id):
        patient = get_object_or_404(BenhNhan.objects.select_related("MaTaiKhoan"), pk=patient_id)
        unsupported_fields = set(request.data) - {"accountActive"}
        if unsupported_fields:
            return Response({"detail": "Hồ sơ người bệnh chỉ được xem; admin chỉ có thể thay đổi trạng thái tài khoản."}, status=400)
        if "accountActive" not in request.data:
            return Response({"detail": "Chỉ có thể cập nhật trạng thái tài khoản người bệnh."}, status=400)
        if not patient.MaTaiKhoan_id:
            return Response({"detail": "Hồ sơ này chưa liên kết tài khoản để thay đổi trạng thái."}, status=400)
        try:
            patient.MaTaiKhoan.TrangThai = active(
                {"active": request.data["accountActive"]},
                current=patient.MaTaiKhoan.TrangThai,
            )
            patient.MaTaiKhoan.save(update_fields=["TrangThai"])
        except ValueError as error:
            return Response({"detail": str(error)}, status=400)

        return Response(_patient_item(patient))