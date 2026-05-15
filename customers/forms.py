from django import forms
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from customers.models import CreditSale, Payment


class ClientSearchForm(forms.Form):
    """Fast lookup by code, phone, or name."""

    query = forms.CharField(
        label=_("Search"),
        required=False,
        widget=forms.TextInput(
            attrs={
                "id": "iv-client-search-query",
                "placeholder": _("Name, phone, or customer code"),
                "autofocus": True,
                "class": "iv-input",
                "autocomplete": "off",
                "aria-autocomplete": "list",
                "aria-controls": "iv-client-search-results",
                "role": "combobox",
            }
        ),
    )


class PaymentQuickForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ("credit_sale", "amount", "paid_at", "reference", "notes")
        widgets = {
            "credit_sale": forms.Select(attrs={"class": "iv-input"}),
            "amount": forms.NumberInput(attrs={"class": "iv-input", "step": "0.01", "min": "0.01"}),
            "paid_at": forms.DateInput(attrs={"class": "iv-input", "type": "date"}),
            "reference": forms.TextInput(attrs={"class": "iv-input"}),
            "notes": forms.Textarea(attrs={"class": "iv-input", "rows": 2}),
        }

    def __init__(self, *args, client=None, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.data and "paid_at" in self.fields:
            self.fields["paid_at"].initial = timezone.now().date()
        if client is None:
            return
        qs = CreditSale.objects.filter(client=client, remaining_balance__gt=0).order_by("-sold_at")
        self.fields["credit_sale"].queryset = qs
        if qs.count() == 1:
            self.fields["credit_sale"].initial = qs.first().pk
