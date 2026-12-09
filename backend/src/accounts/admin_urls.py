from django.urls import path

from .admin_api import (
    AdminOverviewAPIView,
    AdminStaffAPIView,
    AdminStaffDetailAPIView,
)

urlpatterns = [
    path("admin/overview/", AdminOverviewAPIView.as_view(), name="admin-overview"),
    path("admin/staff/", AdminStaffAPIView.as_view(), name="admin-staff"),
    path("admin/staff/<str:account_id>/", AdminStaffDetailAPIView.as_view(), name="admin-staff-detail"),
]