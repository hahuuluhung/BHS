import json

from django.db.models import Q
from rest_framework.response import Response
from rest_framework.views import APIView

from src.accounts.models import TaiKhoanBenhNhan, TaiKhoanNhanSu, TaiKhoanQuanTri
from src.accounts.permissions import IsAdminSession
from src.admin_api_utils import paginated
from .models import NhatKyHeThong


def _audit_item(log):
    details = None
    parts = log.HanhDong.split(":", 3)
    if len(parts) == 4:
        try:
            details = json.loads(parts[3])
        except ValueError:
            pass
    return {
        "accountId": log.MaTaiKhoan or "",
        "action": log.HanhDong,
        "time": log.ThoiGian.isoformat(),
        "details": details,
    }


class AdminAuditLogsAPIView(APIView):
    permission_classes = [IsAdminSession]

    def get(self, request):
        queryset = NhatKyHeThong.objects.order_by("-ThoiGian")
        query = request.query_params.get("q", "").strip()
        if query:
            queryset = queryset.filter(Q(MaTaiKhoan__icontains=query) | Q(HanhDong__icontains=query))
        result = paginated(request, queryset, _audit_item)
        account_ids = {item["accountId"] for item in result["items"] if item["accountId"]}
        actor_names = {}
        for model in (TaiKhoanNhanSu, TaiKhoanBenhNhan, TaiKhoanQuanTri):
            actors = model.objects.filter(MaTaiKhoan__in=account_ids)
            for actor in actors:
                actor_names[actor.MaTaiKhoan] = getattr(actor, "HoTen", "") or actor.TenDangNhap
        for item in result["items"]:
            account_id = item.pop("accountId")
            item["actor"] = actor_names.get(account_id, "Hệ thống" if not account_id else "Tài khoản không còn tồn tại")
        return Response(result)