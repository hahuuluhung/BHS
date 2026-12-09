from django.urls import path

from .workflow_api import (
    StaffAppointmentCheckInAPIView,
    StaffAppointmentsAPIView,
    StaffDoctorDirectoryAPIView,
    StaffPatientDirectoryAPIView,
    StaffReceptionSummaryAPIView,
    StaffSessionConclusionAPIView,
    StaffSessionDetailAPIView,
    StaffSessionIntakeAPIView,
    StaffSessionQueueAPIView,
    StaffSessionVitalsAPIView,
    StaffWalkInCreateAPIView,
)

urlpatterns = [
    path("patients/", StaffPatientDirectoryAPIView.as_view(), name="staff-patients"),
    path("doctors/", StaffDoctorDirectoryAPIView.as_view(), name="staff-doctors"),
    path("appointments/", StaffAppointmentsAPIView.as_view(), name="staff-appointments"),
    path("reception/summary/", StaffReceptionSummaryAPIView.as_view(), name="staff-reception-summary"),
    path(
        "appointments/<str:appointment_id>/check-in/",
        StaffAppointmentCheckInAPIView.as_view(),
        name="staff-appointment-check-in",
    ),
    path("walk-ins/", StaffWalkInCreateAPIView.as_view(), name="staff-walk-in-create"),
    path("sessions/", StaffSessionQueueAPIView.as_view(), name="staff-session-queue"),
    path(
        "sessions/<str:session_id>/intake/",
        StaffSessionIntakeAPIView.as_view(),
        name="staff-session-intake",
    ),
    path(
        "sessions/<str:session_id>/vitals/",
        StaffSessionVitalsAPIView.as_view(),
        name="staff-session-vitals",
    ),
    path(
        "sessions/<str:session_id>/conclusion/",
        StaffSessionConclusionAPIView.as_view(),
        name="staff-session-conclusion",
    ),
    path("sessions/<str:session_id>/", StaffSessionDetailAPIView.as_view(), name="staff-session-detail"),
]