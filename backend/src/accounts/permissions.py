from rest_framework.permissions import BasePermission

from src.audit_logs.services import record_request_action


def _record_denied_access(request):
    try:
        record_request_action(
            request,
            "ACCESS_DENIED",
            f"{request.method} {request.path}",
        )
    except Exception:
        return


class IsPatientSession(BasePermission):
    def has_permission(self, request, view):
        allowed = (
            request.user
            and request.user.is_authenticated
            and getattr(request.user, "account_type", None) == "patient"
        )
        if not allowed:
            _record_denied_access(request)
        return allowed


class IsAdminSession(BasePermission):
    def has_permission(self, request, view):
        allowed = (
            request.user
            and request.user.is_authenticated
            and getattr(request.user, "account_type", None) == "admin"
        )
        if not allowed:
            _record_denied_access(request)
        return allowed


class IsStaffSession(BasePermission):
    allowed_roles = None

    def has_permission(self, request, view):
        account = getattr(request.user, "account", None)
        allowed = not (
            not request.user
            or not request.user.is_authenticated
            or getattr(request.user, "account_type", None) != "staff"
            or account is None
        )
        if not allowed:
            _record_denied_access(request)
            return False
        role_allowed = self.allowed_roles is None or account.MaVaiTro_id in self.allowed_roles
        if not role_allowed:
            _record_denied_access(request)
        return role_allowed


class IsReceptionSession(IsStaffSession):
    allowed_roles = {"TT"}


class IsNurseSession(IsStaffSession):
    allowed_roles = {"DD"}


class IsDoctorSession(IsStaffSession):
    allowed_roles = {"BS"}