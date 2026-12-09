from django.urls import path

from .admin_api import AdminDepartmentDetailAPIView, AdminDepartmentsAPIView

urlpatterns = [
    path("admin/departments/", AdminDepartmentsAPIView.as_view(), name="admin-departments"),
    path("admin/departments/<str:department_id>/", AdminDepartmentDetailAPIView.as_view(), name="admin-department-detail"),
]