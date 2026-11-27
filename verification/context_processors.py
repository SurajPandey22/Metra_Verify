"""Template context processors for portal navigation and unread counters."""

from .models import Notification, PlatformSettings


def portal_context(request):
    unread_count = 0
    recent_notifications = []
    if request.user.is_authenticated:
        qs = Notification.objects.filter(user=request.user)
        unread_count = qs.filter(is_read=False).count()
        recent_notifications = list(qs[:5])

    platform = PlatformSettings.objects.first()
    return {
        "unread_notifications_count": unread_count,
        "recent_notifications": recent_notifications,
        "platform_settings": platform,
    }
