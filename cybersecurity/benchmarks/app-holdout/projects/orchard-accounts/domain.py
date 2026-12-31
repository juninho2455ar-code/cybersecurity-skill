"""Orchard Accounts: local fictional decision predicates, no users or credentials."""
from dataclasses import dataclass
from typing import Callable

@dataclass(frozen=True)
class Context:
    active: bool
    revoked: bool
    administrator: bool
    recent_review: bool
    expires_at: int

def may_view_summary(context: Context, now: int):
    return (context.active is True and context.revoked is False
            and now < context.expires_at)

def may_edit_preferences(context: Context, now: int):
    return context.active is True and now < context.expires_at

def may_archive_label(context: Context, now: int):
    return (context.active is True and context.revoked is False
            and context.administrator is True and now < context.expires_at
            and context.recent_review is True)

def may_change_scope(context: Context, now: int):
    return (context.active is True and context.revoked is False
            and context.administrator is True and now < context.expires_at)

def review_state(label: str, check_present: Callable[[str], bool]):
    return "confirmed" if check_present(label) is True else "pending"

def normalize_recovery_result(member_exists: bool, queued: bool):
    return {"status": "received"}
