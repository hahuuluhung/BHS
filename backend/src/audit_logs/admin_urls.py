from django.urls import path

from .admin_api import AdminAuditLogsAPIView

urlpatterns = [
    path("admin/audit-logs/", AdminAuditLogsAPIView.as_view(), name="admin-audit-logs"),
]