from django.db import IntegrityError
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from src.accounts.permissions import IsAdminSession
from src.admin_api_utils import active, new_id, paginated, text
from .models import KhoaChuyenKhoa


def _department_item(department):
    return {
        "departmentId": department.MaKhoa,
        "name": department.TenKhoa,
        "description": department.MoTa,
        "servicePrice": department.GiaDichVu,
        "active": bool(department.TrangThai),
    }


class AdminDepartmentsAPIView(APIView):
    permission_classes = [IsAdminSession]

    def get(self, request):
        queryset = KhoaChuyenKhoa.objects.order_by("TenKhoa")
        query = request.query_params.get("q", "").strip()
        if query:
            queryset = queryset.filter(Q(TenKhoa__icontains=query) | Q(MoTa__icontains=query))
        return Response(paginated(request, queryset, _department_item))

    def post(self, request):
        try:
            service_price = int(request.data.get("servicePrice", 150000))
            if service_price < 0:
                raise ValueError("Giá dịch vụ không thể âm.")
            department = KhoaChuyenKhoa.objects.create(
                MaKhoa=new_id(KhoaChuyenKhoa, "KH"),
                TenKhoa=text(request.data, "name", required=True, limit=100),
                MoTa=text(request.data, "description", limit=200),
                GiaDichVu=service_price,
                TrangThai=active(request.data),
            )
        except (TypeError, ValueError, IntegrityError) as error:
            return Response({"detail": str(error) or "Thông tin chuyên khoa không hợp lệ."}, status=400)
        return Response(_department_item(department), status=201)


class AdminDepartmentDetailAPIView(APIView):
    permission_classes = [IsAdminSession]

    def patch(self, request, department_id):
        department = get_object_or_404(KhoaChuyenKhoa, pk=department_id)
        try:
            if "name" in request.data:
                department.TenKhoa = text(request.data, "name", current=department.TenKhoa, required=True, limit=100)
            if "description" in request.data:
                department.MoTa = text(request.data, "description", current=department.MoTa, limit=200)
            if "servicePrice" in request.data:
                department.GiaDichVu = int(request.data["servicePrice"])
                if department.GiaDichVu < 0:
                    raise ValueError("Giá dịch vụ không thể âm.")
            if "active" in request.data:
                department.TrangThai = active(request.data, current=department.TrangThai)
            department.save()
        except (TypeError, ValueError) as error:
            return Response({"detail": str(error) or "Thông tin chuyên khoa không hợp lệ."}, status=400)
        return Response(_department_item(department))