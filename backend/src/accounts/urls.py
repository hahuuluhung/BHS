from django.urls import path

from .session_views import (
    AuthLogoutAPIView,
    AuthSessionAPIView,
    AdminSessionLoginAPIView,
    AuthProfileAPIView,
    CsrfTokenAPIView,
    ChangePasswordAPIView,
    PatientSessionLoginAPIView,
    PatientRegistrationAPIView,
    StaffDirectoryAPIView,
    StaffSessionLoginAPIView,
)

urlpatterns = [
    path("auth/csrf/", CsrfTokenAPIView.as_view(), name="auth-csrf"),
    path("auth/session/", AuthSessionAPIView.as_view(), name="auth-session"),
    path("auth/profile/", AuthProfileAPIView.as_view(), name="auth-profile"),
    path("auth/change-password/", ChangePasswordAPIView.as_view(), name="auth-change-password"),
    path("auth/logout/", AuthLogoutAPIView.as_view(), name="auth-logout"),
    path("TaiKhoanBenhNhan/login/", PatientSessionLoginAPIView.as_view(), name="patient-login"),
    path("TaiKhoanBenhNhan/register/", PatientRegistrationAPIView.as_view(), name="patient-register"),
    path("TaiKhoanNhanSu/login/", StaffSessionLoginAPIView.as_view(), name="staff-login"),
    path("TaiKhoanQuanTri/login/", AdminSessionLoginAPIView.as_view(), name="admin-login"),
    path("TaiKhoanNhanSu/", StaffDirectoryAPIView.as_view(), name="staff-directory"),
]