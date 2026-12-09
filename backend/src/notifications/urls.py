from django.urls import path

from .api import (
    AdminAnnouncementsAPIView,
    PatientAnnouncementsAPIView,
)


urlpatterns = [
    path("admin/notifications/", AdminAnnouncementsAPIView.as_view(), name="admin-notifications"),
    path("mobile/patient/notifications/", PatientAnnouncementsAPIView.as_view(), name="patient-notifications"),
]