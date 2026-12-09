from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("src.notifications.urls")),
    path("accounts/", include("src.accounts.urls")),
    path("accounts/", include("src.accounts.admin_urls")),
    path("accounts/", include("src.patients.admin_urls")),
    path("accounts/", include("src.organization.admin_urls")),
    path("accounts/", include("src.appointments.admin_urls")),
    path("accounts/", include("src.audit_logs.admin_urls")),
    path("api/", include("src.accounts.admin_urls")),
    path("api/", include("src.patients.admin_urls")),
    path("api/", include("src.organization.admin_urls")),
    path("api/", include("src.appointments.admin_urls")),
    path("api/", include("src.audit_logs.admin_urls")),
    path("api/staff/", include("src.medical_records.workflow_urls")),
    path("api/mobile/", include("src.accounts.mobile_urls")),
    path("api/mobile/", include("src.appointments.urls")),
    path("api/mobile/", include("src.medical_records.mobile_urls")),
    path("api/mobile/", include("src.payment.urls")),
    path("api/", include("src.accounts.urls")),
]
