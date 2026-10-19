
from django.conf import settings
from django.contrib import messages
from django.db import transaction
from core.bot_api import read_bot_payload
from advertisements.models import normalize_telegram_username
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse, reverse_lazy
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.views.generic import DetailView, FormView, ListView

from .forms import PremiumActivateForm
from .models import PremiumOrder, PremiumPackage


def telegram_profile_url(value):
    username = normalize_telegram_username(value)
    return f"https://t.me/{username}" if username else ""


def can_manage_payments(user):
    return user.is_staff and user.has_perms(("payments.add_premiumorder", "payments.change_premiumorder"))


class PremiumPageContextMixin:
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if "packages" not in context:
            context["packages"] = PremiumPackage.objects.filter(is_active=True)
        context["is_payment_admin"] = can_manage_payments(self.request.user)
        context["admin_telegram_username"] = getattr(settings, "ADMIN_TELEGRAM_USERNAME", "")
        context["admin_telegram_link"] = telegram_profile_url(
            getattr(settings, "ADMIN_TELEGRAM_USERNAME", "")
        )
        if can_manage_payments(self.request.user):
            if "form" not in context:
                context["form"] = PremiumActivateForm(user=self.request.user)
            orders_qs = PremiumOrder.objects.all()
        else:
            orders_qs = PremiumOrder.objects.filter(user=self.request.user)
        context["orders"] = (
            orders_qs
            .select_related("advertisement", "package")
            .order_by("-created_at")[:8]
        )
        return context


class PremiumPackageListView(LoginRequiredMixin, PremiumPageContextMixin, ListView):
    model = PremiumPackage
    template_name = "payments/packages.html"
    context_object_name = "packages"

    def get_queryset(self):
        return PremiumPackage.objects.filter(is_active=True)


class PremiumActivateView(LoginRequiredMixin, UserPassesTestMixin, PremiumPageContextMixin, FormView):
    form_class = PremiumActivateForm
    template_name = "payments/packages.html"
    success_url = reverse_lazy("payments:packages")

    def test_func(self):
        return can_manage_payments(self.request.user)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    @transaction.atomic
    def form_valid(self, form):
        advertisement = form.cleaned_data["advertisement"]
        order = PremiumOrder.objects.create(
            user=advertisement.owner,
            created_by=self.request.user,
            advertisement=advertisement,
            package=form.cleaned_data["package"],
            provider="admin",
            payment_method=form.cleaned_data["payment_method"],
            amount_paid=form.cleaned_data["amount_paid"],
            payment_note=form.cleaned_data.get("payment_note", ""),
            admin_note=form.cleaned_data.get("admin_note", ""),
        )
        if form.cleaned_data.get("activate_now"):
            order.activate()
        self.order = order
        messages.success(
            self.request,
            "Admin premium to'lovi saqlandi.",
        )
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("payments:order_detail", kwargs={"order_code": self.order.order_code})


class PremiumOrderDetailView(LoginRequiredMixin, DetailView):
    model = PremiumOrder
    template_name = "payments/order_detail.html"
    context_object_name = "order"
    slug_field = "order_code"
    slug_url_kwarg = "order_code"

    def get_queryset(self):
        if can_manage_payments(self.request.user):
            return PremiumOrder.objects.all().select_related("advertisement", "package")
        return PremiumOrder.objects.filter(user=self.request.user).select_related(
            "advertisement",
            "package",
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        username = getattr(settings, "PAYMENT_TELEGRAM_USERNAME", "")
        context["telegram_username"] = username
        if username:
            base_url = telegram_profile_url(username)
            context["telegram_link"] = f"{base_url}?start=pay_{self.object.order_code}"
        context["payment_message"] = (
            f"Premium to'lov: {self.object.order_code}. "
            f"Anketa: {self.object.advertisement.title}. "
            f"Paket: {self.object.package.name}."
        )
        return context


@csrf_exempt
@require_POST
@transaction.atomic
def telegram_payment_confirm(request):
    payload, error = read_bot_payload(request)
    if error is not None:
        return error
    order_code = payload.get("order_code")
    if not isinstance(order_code, str) or not 1 <= len(order_code) <= 24:
        return JsonResponse({"ok": False, "error": "invalid_order_code"}, status=400)
    order = get_object_or_404(PremiumOrder.objects.select_for_update(), order_code=order_code)
    if order.status in {PremiumOrder.Status.PAID, PremiumOrder.Status.CANCELLED}:
        return JsonResponse({"ok": False, "error": "order_closed"}, status=400)
    order.mark_review(
        telegram_user_id=payload.get("telegram_user_id"),
        telegram_username=payload.get("telegram_username", ""),
    )
    return JsonResponse({"ok": True, "order_code": order.order_code})
