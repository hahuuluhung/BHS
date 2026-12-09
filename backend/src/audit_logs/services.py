from uuid import uuid4

from django.utils import timezone

from .models import NhatKyHeThong


def _new_log_id(using="default"):
    for _ in range(10):
        log_id = f"NK{uuid4().hex[:8].upper()}"
        if not NhatKyHeThong.objects.using(using).filter(pk=log_id).exists():
            return log_id
    raise RuntimeError("Không thể tạo mã nhật ký hệ thống.")


def record_audit_event(account_id, action, *, using="default"):
    return NhatKyHeThong.objects.using(using).create(
        MaNhatKy=_new_log_id(using),
        MaTaiKhoan=str(account_id)[:10] if account_id else None,
        HanhDong=str(action),
    )


def record_request_action(request, action, description=""):
    principal = getattr(request, "user", None)
    account = getattr(principal, "account", None)
    account_type = getattr(principal, "account_type", "anonymous")
    account_id = getattr(account, "MaTaiKhoan", None)
    if not account_id:
        session = getattr(request, "session", None)
        account_id = session.get("bhs_account_id") if session is not None else None
    return record_audit_event(account_id, action)


def cleanup_old_audit_logs(today=None, *, using="default"):
    today = today or timezone.localdate()
    month_index = today.year * 12 + today.month - 1 - 3
    year, month = divmod(month_index, 12)
    cutoff_date = today.replace(year=year, month=month + 1, day=1)
    cutoff = timezone.make_aware(
        timezone.datetime.combine(cutoff_date, timezone.datetime.min.time()),
        timezone.get_current_timezone(),
    )
    deleted, _ = NhatKyHeThong.objects.using(using).filter(ThoiGian__lt=cutoff).delete()
    return deleted