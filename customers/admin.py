from django.contrib import admin
from django.contrib.admin.models import LogEntry
from django.contrib.auth.models import Group, User
from django.contrib.contenttypes.models import ContentType
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, TabularInline

from customers.models import Client, CreditLineItem, CreditSale, Notification, Payment


class CreditLineInline(TabularInline):
    model = CreditLineItem
    extra = 0


class PaymentInline(TabularInline):
    model = Payment
    extra = 0


@admin.register(Client)
class ClientAdmin(ModelAdmin):
    list_display = ("customer_code", "name", "phone", "_outstanding", "updated_at")
    search_fields = ("customer_code", "name", "phone")
    ordering = ("name",)

    @admin.display(description=_("Outstanding"))
    def _outstanding(self, obj: Client) -> str:
        return str(obj.outstanding_balance)


@admin.register(CreditSale)
class CreditSaleAdmin(ModelAdmin):
    list_display = (
        "id",
        "client",
        "reference",
        "sold_at",
        "due_date",
        "total_amount",
        "remaining_balance",
    )
    list_filter = ("sold_at", "due_date")
    search_fields = ("reference", "client__customer_code", "client__name", "client__phone")
    autocomplete_fields = ("client",)
    inlines = (CreditLineInline, PaymentInline)
    date_hierarchy = "sold_at"

    readonly_fields = ("remaining_balance", "created_at", "updated_at")

    actions = ["action_recalculate_balances"]

    @admin.action(description=_("Recalculate remaining balances"))
    def action_recalculate_balances(self, request, queryset):
        for sale in queryset.iterator():
            sale.recalc_balance()


@admin.register(Payment)
class PaymentAdmin(ModelAdmin):
    list_display = ("credit_sale", "amount", "paid_at", "reference")
    autocomplete_fields = ("credit_sale",)
    date_hierarchy = "paid_at"
    search_fields = ("reference", "credit_sale__reference", "credit_sale__client__customer_code")


@admin.register(Notification)
class NotificationAdmin(ModelAdmin):
    list_display = ("title", "credit_sale", "is_dismissed", "created_at")
    list_filter = ("is_dismissed", "created_at")
    search_fields = ("title", "body", "code")
    actions = ("mark_dismissed", "mark_active")

    @admin.action(description=_("Mark dismissed"))
    def mark_dismissed(self, request, queryset):
        queryset.update(is_dismissed=True)

    @admin.action(description=_("Mark active (restore)"))
    def mark_active(self, request, queryset):
        queryset.update(is_dismissed=False)


@admin.register(CreditLineItem)
class CreditLineItemAdmin(ModelAdmin):
    list_display = ("credit_sale", "part_name", "quantity", "unit_price")


admin.site.site_header = _("Customer credits")
admin.site.site_title = _("Invoicer")
admin.site.index_title = _("Administration")

for _hidden_model in (
    Group,
    User,
    ContentType,
    LogEntry,
):
    try:
        admin.site.unregister(_hidden_model)
    except admin.sites.NotRegistered:
        pass
