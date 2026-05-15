from datetime import date, datetime, timedelta

from django.http import JsonResponse
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext
from django.views.decorators.http import require_POST

from customers.forms import ClientSearchForm, PaymentQuickForm
from customers.models import Client, CreditSale, Notification, Payment
from customers.services.reminders import chart_series, sync_credit_reminders


def _parse_date(raw: str | None, default: date) -> date:
    if not raw:
        return default
    try:
        return datetime.strptime(raw, "%Y-%m-%d").date()
    except ValueError:
        return default


def _quick_search_clients(term: str, limit: int = 12) -> list[Client]:
    term = (term or "").strip()
    if not term:
        return []

    qs_code = Client.objects.filter(customer_code__iexact=term)
    code_count = qs_code.count()
    if code_count == 1:
        return list(qs_code[:limit])
    if code_count > 1:
        return list(qs_code.order_by("name")[:limit])

    qs_phone = Client.objects.filter(phone__iexact=term).order_by("name")
    phone_count = qs_phone.count()
    if phone_count == 1:
        return list(qs_phone[:limit])
    if phone_count > 1:
        return list(qs_phone[:limit])

    digits = "".join(ch for ch in term if ch.isdigit())
    fuzzy = Q(name__icontains=term) | Q(phone__icontains=term)
    if digits and len(digits) >= 4:
        fuzzy |= Q(phone__icontains=digits)
    return list(Client.objects.filter(fuzzy).order_by("name").distinct()[:limit])


@staff_member_required
def dashboard(request):
    sync_credit_reminders()

    today = timezone.now().date()
    default_from = today - timedelta(days=30)

    date_from = _parse_date(request.GET.get("date_from"), default_from)
    date_to = _parse_date(request.GET.get("date_to"), today)
    if date_to < date_from:
        date_from, date_to = date_to, date_from

    series = chart_series(date_from, date_to)

    hist_sales = (
        CreditSale.objects.filter(sold_at__gte=date_from, sold_at__lte=date_to)
        .select_related("client")
        .order_by("-sold_at", "-id")[:200]
    )
    hist_payments = (
        Payment.objects.filter(paid_at__gte=date_from, paid_at__lte=date_to)
        .select_related("credit_sale", "credit_sale__client")
        .order_by("-paid_at", "-id")[:200]
    )

    raw_q = (request.GET.get("q") or request.GET.get("query") or "").strip()
    matches: list[Client] = []
    if raw_q:
        matches = _quick_search_clients(raw_q)
        if len(matches) == 1:
            return redirect("client_detail", pk=matches[0].pk)

    search_form = ClientSearchForm(initial={"query": raw_q})

    return render(
        request,
        "customers/dashboard.html",
        {
            "search_form": search_form,
            "matches": matches,
            "query": raw_q,
            "date_from": date_from,
            "date_to": date_to,
            "chart_data": series,
            "hist_sales": hist_sales,
            "hist_payments": hist_payments,
            "empty_autocomplete_msg": gettext("No matching clients."),
        },
    )


@staff_member_required
def client_detail(request, pk: int):
    client = get_object_or_404(Client, pk=pk)
    sync_credit_reminders()

    sales_qs = client.credit_sales.prefetch_related("lines", "payments").order_by("-sold_at", "-id")

    if request.method == "POST":
        pay_form = PaymentQuickForm(request.POST, client=client)
        if pay_form.is_valid():
            pay_form.save()
            return redirect("client_detail", pk=client.pk)
    else:
        pay_form = PaymentQuickForm(client=client)

    return render(
        request,
        "customers/client_detail.html",
        {
            "client": client,
            "sales": sales_qs,
            "payment_form": pay_form,
            "admin_add_sale_url": f"{reverse('admin:customers_creditsale_add')}?client={client.pk}",
        },
    )


@staff_member_required
def client_search_api(request):
    q = (request.GET.get("q") or "").strip()
    if len(q) < 1:
        return JsonResponse({"results": []})

    matches = _quick_search_clients(q, limit=25)
    payload = []
    for c in matches:
        payload.append(
            {
                "id": c.pk,
                "name": c.name,
                "customer_code": c.customer_code,
                "phone": c.phone or "",
                "detail_url": reverse("client_detail", args=[c.pk]),
            }
        )
    return JsonResponse({"results": payload})


@staff_member_required
@require_POST
def dismiss_notification(request, pk: int):
    Notification.objects.filter(pk=pk).update(is_dismissed=True)
    return redirect("dashboard")
