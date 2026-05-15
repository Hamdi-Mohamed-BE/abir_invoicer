"""Reminder notifications + dashboard chart data for open credits."""

import logging
from collections import defaultdict
from datetime import date, datetime, timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from customers.models import CreditSale, Notification, Payment

logger = logging.getLogger(__name__)


def _coerce_day(value):
    return value.date() if isinstance(value, datetime) else value


def _fmt_money(amount: object) -> str:
    try:
        return f"{float(amount):,.2f}"
    except Exception:  # noqa: BLE001
        return str(amount)


def _upsert_notification(sale: CreditSale, code: str, title: str, body: str) -> None:
    Notification.objects.update_or_create(credit_sale=sale, code=code, defaults={"title": title, "body": body})


def _sync_notifications_for_sale(sale: CreditSale, today: date, reminders_before: list[int]) -> None:
    dd = sale.due_date
    delta = (dd - today).days
    balance_display = sale.remaining_balance
    client_label = getattr(sale.client, "name", "?")
    ref = sale.reference or f"#{sale.pk}"

    if delta < 0:
        code = f"overdue_{sale.pk}"
        title = _("Payment overdue — %(client)s") % {"client": client_label}
        body = _("Credit %(ref)s • due %(duedate)s (%(days)s days overdue) • remaining %(amt)s.") % {
            "ref": ref,
            "duedate": dd.isoformat(),
            "days": sale.overdue_days(),
            "amt": _fmt_money(balance_display),
        }
        _upsert_notification(sale, code, str(title), str(body))
        return

    if delta == 0:
        code = f"due_today_{sale.pk}_{dd.isoformat()}"
        title = _("Payment due today — %(client)s") % {"client": client_label}
        body = _("Credit %(ref)s • due TODAY (%(duedate)s) • remaining %(amt)s.") % {
            "ref": ref,
            "duedate": dd.isoformat(),
            "amt": _fmt_money(balance_display),
        }
        _upsert_notification(sale, code, str(title), str(body))
        return

    for n in reminders_before:
        if delta != n:
            continue
        code = f"before_{sale.pk}_{dd.isoformat()}_{n}d"
        title = _("Upcoming payment — %(client)s") % {"client": client_label}
        body = _("Credit %(ref)s • due %(duedate)s in %(days)s day(s) • remaining %(amt)s.") % {
            "ref": ref,
            "duedate": dd.isoformat(),
            "days": n,
            "amt": _fmt_money(balance_display),
        }
        _upsert_notification(sale, code, str(title), str(body))


@transaction.atomic
def sync_credit_reminders(now: date | None = None) -> int:
    today = now or timezone.now().date()
    reminders_before = sorted(list(getattr(settings, "CREDIT_REMINDER_DAYS_BEFORE", [7, 3, 1])))

    queryset = CreditSale.objects.filter(remaining_balance__gt=0).select_related("client")

    for sale in queryset.iterator():
        try:
            _sync_notifications_for_sale(sale, today, reminders_before)
        except Exception:  # noqa: BLE001
            logger.exception("Reminder sync failed for credit sale %s", sale.pk)

    Notification.objects.filter(credit_sale__remaining_balance__lte=0).delete()
    return 0


def chart_series(day_from: date, day_to: date) -> dict[str, object]:
    """Build daily totals for charts.

    Aggregation is done in Python instead of SQLite ``TruncDate`` + ``Sum`` so we
    never hit Django's SQLite user-defined datetime helpers (they turn parse
    errors into OperationalError during ``GROUP BY``).
    """

    credit_map: defaultdict[date, float] = defaultdict(float)
    pay_map: defaultdict[date, float] = defaultdict(float)

    for sold_at, total in CreditSale.objects.filter(
        sold_at__gte=day_from, sold_at__lte=day_to
    ).values_list("sold_at", "total_amount"):
        if sold_at is None:
            continue
        credit_map[_coerce_day(sold_at)] += float(total or 0)

    for paid_at, amount in Payment.objects.filter(
        paid_at__gte=day_from, paid_at__lte=day_to
    ).values_list("paid_at", "amount"):
        if paid_at is None:
            continue
        pay_map[_coerce_day(paid_at)] += float(amount or 0)

    labels: list[str] = []
    credit_vals: list[float] = []
    payment_vals: list[float] = []

    cur = day_from
    span_days = max((day_to - day_from).days, 0)
    for _ in range(span_days + 1):
        labels.append(cur.isoformat())
        credit_vals.append(float(credit_map.get(cur, 0.0)))
        payment_vals.append(float(pay_map.get(cur, 0.0)))
        cur += timedelta(days=1)

    return {"labels": labels, "credits": credit_vals, "payments": payment_vals}
