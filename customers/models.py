from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Client(models.Model):
    customer_code = models.CharField(_("Customer code"), max_length=64, unique=True, db_index=True)
    name = models.CharField(_("Name"), max_length=255)
    phone = models.CharField(_("Phone"), max_length=64, blank=True, db_index=True)
    notes = models.TextField(_("Notes"), blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Client")
        verbose_name_plural = _("Clients")
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.customer_code})"

    @property
    def outstanding_balance(self) -> Decimal:
        agg = CreditSale.objects.filter(client=self).aggregate(models.Sum("remaining_balance"))
        total = agg.get("remaining_balance__sum") or Decimal("0")
        return total.quantize(Decimal("0.01"))


class CreditSale(models.Model):
    """A sale on credit with line items (parts), due date, and payment history."""

    client = models.ForeignKey(Client, on_delete=models.PROTECT, related_name="credit_sales", verbose_name=_("Client"))
    reference = models.CharField(_("Sale reference"), max_length=128, blank=True)
    sold_at = models.DateField(_("Sale date"))
    due_date = models.DateField(_("Due date"))
    notes = models.TextField(_("Notes"), blank=True)

    total_amount = models.DecimalField(_("Total amount"), max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    remaining_balance = models.DecimalField(_("Remaining balance (cached)"), max_digits=14, decimal_places=2, default=Decimal("0"))

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Credit sale")
        verbose_name_plural = _("Credit sales")
        ordering = ["-sold_at", "-id"]

    def __str__(self) -> str:
        return f"{self.client.customer_code} — {self.total_amount}"

    def _sum_payments(self) -> Decimal:
        val = self.payments.aggregate(s=Sum("amount"))["s"] or Decimal("0")
        return val.quantize(Decimal("0.01"))

    def recalc_balance(self) -> Decimal:
        bal = self.total_amount - self._sum_payments()
        if bal < 0:
            bal = Decimal("0")
        new_remaining = bal.quantize(Decimal("0.01"))
        if self.pk and new_remaining != self.remaining_balance:
            CreditSale.objects.filter(pk=self.pk).update(
                remaining_balance=new_remaining,
                updated_at=timezone.now(),
            )
            self.remaining_balance = new_remaining
        elif self.pk is None:
            self.remaining_balance = new_remaining

        return new_remaining

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.recalc_balance()

    @property
    def payments_total(self) -> Decimal:
        return self._sum_payments()

    @property
    def balance_remaining(self) -> Decimal:
        return self.remaining_balance

    def is_overdue(self) -> bool:
        if self.remaining_balance <= 0:
            return False
        return timezone.now().date() > self.due_date

    def overdue_days(self) -> int:
        if self.remaining_balance <= 0:
            return 0
        today = timezone.now().date()
        if today <= self.due_date:
            return 0
        return (today - self.due_date).days


class CreditLineItem(models.Model):
    credit_sale = models.ForeignKey(
        CreditSale, on_delete=models.CASCADE, related_name="lines", verbose_name=_("Credit sale")
    )
    part_name = models.CharField(_("Part / description"), max_length=512)
    quantity = models.DecimalField(_("Quantity"), max_digits=14, decimal_places=3, validators=[MinValueValidator(Decimal("0.001"))])
    unit_price = models.DecimalField(_("Unit price"), max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Line item")
        verbose_name_plural = _("Line items")
        ordering = ["id"]

    def __str__(self) -> str:
        return self.part_name

    @property
    def line_total(self) -> Decimal:
        return (self.quantity * self.unit_price).quantize(Decimal("0.01"))


class Payment(models.Model):
    credit_sale = models.ForeignKey(CreditSale, on_delete=models.CASCADE, related_name="payments", verbose_name=_("Credit sale"))
    amount = models.DecimalField(_("Amount"), max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    paid_at = models.DateField(_("Payment date"))
    reference = models.CharField(_("Receipt / reference"), max_length=255, blank=True)
    notes = models.TextField(_("Notes"), blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Payment")
        verbose_name_plural = _("Payments")
        ordering = ["-paid_at", "-id"]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.credit_sale.recalc_balance()

    def delete(self, *args, **kwargs):
        sale = self.credit_sale
        super().delete(*args, **kwargs)
        sale.recalc_balance()


class Notification(models.Model):
    code = models.CharField(max_length=64, db_index=True)
    credit_sale = models.ForeignKey(
        CreditSale, on_delete=models.CASCADE, related_name="notifications", verbose_name=_("Credit sale")
    )
    title = models.CharField(_("Title"), max_length=255)
    body = models.TextField(_("Message"))
    is_dismissed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Notification")
        verbose_name_plural = _("Notifications")
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["credit_sale", "code"], name="uniq_credit_notification_code"),
        ]

    def __str__(self) -> str:
        return self.title
