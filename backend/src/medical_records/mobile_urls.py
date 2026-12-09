from django.urls import path

from .workflow_api import PatientSessionIntakeAPIView

urlpatterns = [
    path(
        "patient/sessions/<str:session_id>/intake/",
        PatientSessionIntakeAPIView.as_view(),
        name="mobile-patient-session-intake",
    ),
]