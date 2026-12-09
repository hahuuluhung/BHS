from django.urls import path

from .mobile_api import MobilePatientOverviewAPIView
from .session_views import MobilePatientLoginAPIView

urlpatterns = [
    path("auth/login/", MobilePatientLoginAPIView.as_view(), name="mobile-patient-login"),
    path("patient/overview/", MobilePatientOverviewAPIView.as_view(), name="mobile-patient-overview"),
]
