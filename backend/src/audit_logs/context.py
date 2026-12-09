from contextvars import ContextVar
from dataclasses import dataclass


@dataclass(frozen=True)
class AuditActor:
    account_id: str | None
    account_type: str


current_audit_actor = ContextVar("current_audit_actor", default=None)