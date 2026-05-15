from customers.models import Notification


def active_notifications(request):
    user = getattr(request, "user", None)
    if not (
        user
        and user.is_authenticated
        and getattr(user, "is_staff", False)
    ):
        return {"invoicer_notifications": [], "invoicer_notifications_count": 0}

    unread_qs = Notification.objects.filter(is_dismissed=False).order_by("-created_at")
    unread = list(unread_qs[:15])
    count = unread_qs.count()
    return {
        "invoicer_notifications": unread,
        "invoicer_notifications_count": count,
    }
