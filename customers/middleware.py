import time

from django.utils.deprecation import MiddlewareMixin

from customers.services.reminders import sync_credit_reminders


_THROTTLE_SECONDS = 120


class ReminderSyncMiddleware(MiddlewareMixin):
    """Refresh due-date reminders occasionally while staff browse the site."""

    _SESSION_KEY_LAST = "_invoicer_reminder_sync_unix"

    def process_request(self, request):
        user = getattr(request, "user", None)
        if (
            user is None
            or not user.is_authenticated
            or not getattr(user, "is_staff", False)
        ):
            return None

        session = getattr(request, "session", None)
        if session is None:
            return None

        now = int(time.time())
        try:
            last = int(session.get(self._SESSION_KEY_LAST) or 0)
        except Exception:  # noqa: BLE001
            last = 0

        if now - last < _THROTTLE_SECONDS:
            return None

        sync_credit_reminders()
        session[self._SESSION_KEY_LAST] = now
        session.modified = True
        return None
