from django.urls import path

from .admin_api import (
    AdminAppointmentsAPIView,
    AdminCancelAppointmentAPIView,
    AdminScheduleDetailAPIView,
    AdminSchedulesAPIView,
    AdminSlotDetailAPIView,
    AdminSlotsAPIView,
)

urlpatterns = [
    path("admin/schedules/", AdminSchedulesAPIView.as_view(), name="admin-schedules"),
    path("admin/schedules/<str:schedule_id>/", AdminScheduleDetailAPIView.as_view(), name="admin-schedule-detail"),
    path("admin/slots/", AdminSlotsAPIView.as_view(), name="admin-slots"),
    path("admin/slots/<str:slot_id>/", AdminSlotDetailAPIView.as_view(), name="admin-slot-detail"),
    path("admin/appointments/", AdminAppointmentsAPIView.as_view(), name="admin-appointments"),
    path("admin/appointments/<str:appointment_id>/cancel/", AdminCancelAppointmentAPIView.as_view(), name="admin-appointment-cancel"),
]