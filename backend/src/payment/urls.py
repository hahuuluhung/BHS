from django.urls import path

from .mobile_api import MobilePatientInvoicesAPIView

urlpatterns = [
    path("patient/invoices/", MobilePatientInvoicesAPIView.as_view(), name="mobile-patient-invoices"),
]