"""Shared utility functions for audit logging, notifications, and dates."""

from datetime import date
import calendar

from .models import AuditLog, Notification


def add_months(source_date: date, months: int) -> date:
    """Return a date shifted forward by the given number of months."""
    month = source_date.month - 1 + months
    year = source_date.year + month // 12
    month = month % 12 + 1
    day = min(source_date.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def get_client_ip(request) -> str | None:
    if request is None:
        return None
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_audit(request, actor, action: str, target_type: str, target_id, details: str):
    """Create an AuditLog entry safely."""
    actor_label = "System"
    if actor is not None and getattr(actor, "is_authenticated", False):
        actor_label = actor.display_name
    else:
        actor = None
    AuditLog.objects.create(
        actor=actor,
        actor_label=actor_label,
        action=action,
        target_type=target_type,
        target_id=str(target_id),
        details=details,
        ip_address=get_client_ip(request),
    )


def notify_user(user, title: str, message: str, link: str = "", category: str = Notification.Category.INFO):
    """Create an in-app Notification for a user."""
    if user is None:
        return None
    return Notification.objects.create(
        user=user,
        title=title,
        message=message,
        link=link,
        category=category,
    )
