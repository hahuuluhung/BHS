from .context import AuditActor, current_audit_actor


class AuditContextMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        account_id = request.session.get("bhs_account_id")
        account_type = request.session.get("bhs_account_type")
        if not account_id and getattr(request, "user", None) is not None:
            user = request.user
            if getattr(user, "is_authenticated", False):
                account_id = user.pk
                account_type = "admin" if getattr(user, "is_staff", False) else "user"

        token = current_audit_actor.set(
            AuditActor(str(account_id)[:10] if account_id else None, account_type or "anonymous")
        )
        try:
            return self.get_response(request)
        finally:
            current_audit_actor.reset(token)