from django.urls import path

from .mobile_api import (
    MobilePatientAppointmentsAPIView,
    MobilePatientAppointmentOptionsAPIView,
    MobilePatientCancelAppointmentAPIView,
)

urlpatterns = [
    path(
        "patient/appointment-options/",
        MobilePatientAppointmentOptionsAPIView.as_view(),
        name="mobile-patient-appointment-options",
    ),
    path(
        "patient/appointments/",
        MobilePatientAppointmentsAPIView.as_view(),
        name="mobile-patient-appointments",
    ),
    path(
        "patient/appointments/<str:appointment_id>/",
        MobilePatientCancelAppointmentAPIView.as_view(),
        name="mobile-patient-cancel-appointment",
    ),
]