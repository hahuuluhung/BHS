from django.urls import path

from .admin_api import AdminPatientDetailAPIView, AdminPatientsAPIView

urlpatterns = [
    path("admin/patients/", AdminPatientsAPIView.as_view(), name="admin-patients"),
    path("admin/patients/<str:patient_id>/", AdminPatientDetailAPIView.as_view(), name="admin-patient-detail"),
]