from django.contrib.auth.hashers import check_password, identify_hasher, make_password
from django.utils.crypto import constant_time_compare
from rest_framework.authentication import SessionAuthentication

from .models import TaiKhoanBenhNhan, TaiKhoanNhanSu, TaiKhoanQuanTri


SESSION_ACCOUNT_TYPE_KEY = "bhs_account_type"
SESSION_ACCOUNT_ID_KEY = "bhs_account_id"


class HospitalPrincipal:
    """Custom account identity backed by a Django session."""

    is_authenticated = True
    is_anonymous = False
    is_active = True
    is_staff = False
    is_superuser = False

    def __init__(self, account, account_type):
        self.account = account
        self.account_type = account_type

    @property
    def pk(self):
        return self.account.pk


class HospitalSessionAuthentication(SessionAuthentication):
    """Resolve patient and staff accounts from the Django session cookie."""

    def authenticate(self, request):
        account_type = request.session.get(SESSION_ACCOUNT_TYPE_KEY)
        account_id = request.session.get(SESSION_ACCOUNT_ID_KEY)
        if not account_type or not account_id:
            return None

        account_model = {
            "patient": TaiKhoanBenhNhan,
            "staff": TaiKhoanNhanSu,
            "admin": TaiKhoanQuanTri,
        }.get(account_type)
        if account_model is None:
            request.session.flush()
            return None

        account = account_model.objects.filter(
            pk=account_id,
            TrangThai=1,
        ).first()
        if account is None:
            request.session.flush()
            return None

        self.enforce_csrf(request._request)
        return HospitalPrincipal(account, account_type), None


def verify_account_password(account, password):
    """Accept existing plain-text seed passwords once, then hash them."""
    if not isinstance(password, str) or not password:
        return False

    stored_password = account.MatKhau or ""
    try:
        identify_hasher(stored_password)
    except ValueError:
        if not constant_time_compare(password, stored_password):
            return False
        account.MatKhau = make_password(password)
        account.save(update_fields=["MatKhau"])
        return True

    return check_password(password, stored_password)
