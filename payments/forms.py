from django import forms

from advertisements.models import Advertisement
from .models import PremiumOrder, PremiumPackage


class PremiumActivateForm(forms.Form):
    advertisement = forms.ModelChoiceField(queryset=Advertisement.objects.none())
    package = forms.ModelChoiceField(queryset=PremiumPackage.objects.filter(is_active=True))
    payment_method = forms.ChoiceField(
        choices=PremiumOrder.PaymentMethod.choices,
        initial=PremiumOrder.PaymentMethod.ADMIN_MANUAL,
        label="To'lov usuli",
    )
    amount_paid = forms.IntegerField(required=False, min_value=0, label="To'langan summa")
    payment_note = forms.CharField(
        required=False,
        max_length=240,
        widget=forms.Textarea(attrs={"rows": 3}),
        label="To'lov izohi",
    )
    admin_note = forms.CharField(
        required=False,
        max_length=240,
        widget=forms.Textarea(attrs={"rows": 3}),
        label="Admin izohi",
    )
    activate_now = forms.BooleanField(
        required=False,
        initial=True,
        label="Darhol premium qilish",
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None and user.is_staff:
            self.fields["advertisement"].queryset = Advertisement.objects.filter(
                status=Advertisement.Status.APPROVED, category__is_active=True
            ).select_related("owner", "category")

    def clean(self):
        cleaned = super().clean()
        package = cleaned.get("package")
        amount_paid = cleaned.get("amount_paid")
        if package and amount_paid in (None, ""):
            cleaned["amount_paid"] = package.price
        return cleaned
