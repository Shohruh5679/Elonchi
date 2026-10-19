from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import F, Q
from django.db import transaction
from django.http import FileResponse, Http404, HttpResponse
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django_ratelimit.decorators import ratelimit
from ipaddress import ip_address
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, DetailView, ListView, TemplateView, UpdateView

from interactions.models import AdvertisementView, Favorite, Like
from .filters import AdvertisementFilter
from .forms import AdvertisementForm, ReportForm
from .models import (
    Advertisement,
    AdvertisementImage,
    Category,
    Report,
    normalize_telegram_username,
    validate_ad_image,
)


ADVERTISEMENT_FORM_STEP_FIELDS = {
    1: {
        "first_name",
        "last_name",
        "age",
        "birth_date",
        "gender",
        "height",
        "weight",
        "bust_size",
        "region",
        "city",
        "phone",
        "telegram",
    },
    2: {
        "title",
        "short_description",
        "description",
        "category",
        "hourly_price",
        "daily_price",
        "night_price",
        "negotiable",
    },
    4: {"terms"},
}


def client_ip(request):
    try:
        return str(ip_address(request.META.get("REMOTE_ADDR", "")))
    except ValueError:
        return None


def telegram_profile_url(value, start=None):
    username = normalize_telegram_username(value)
    if not username:
        return ""
    url = f"https://telegram.me/{username}"
    return f"{url}?start={start}" if start else url


def ad_submission_telegram_link(request, ad):
    admin_username = (getattr(settings, "ADMIN_TELEGRAM_USERNAME", "") or "").strip()
    if admin_username:
        return telegram_profile_url(admin_username)
    username = (getattr(settings, "AD_SUBMISSION_TELEGRAM_USERNAME", "") or "").strip()
    if username:
        return telegram_profile_url(username, start=f"ad_{ad.pk}")
    public_url = (getattr(settings, "PUBLIC_TELEGRAM_URL", "") or "").strip()
    if public_url:
        return public_url
    return ""


class UserStateMixin:
    def add_user_state(self, context, ads):
        request = self.request
        if request.user.is_authenticated:
            ad_ids = [ad.pk for ad in ads]
            context["liked_ids"] = set(
                Like.objects.filter(user=request.user, advertisement_id__in=ad_ids)
                .values_list("advertisement_id", flat=True)
            )
            context["favorite_ids"] = set(
                Favorite.objects.filter(user=request.user, advertisement_id__in=ad_ids)
                .values_list("advertisement_id", flat=True)
            )
        else:
            context["liked_ids"] = set()
            context["favorite_ids"] = set()
        return context


class AdvertisementFormStepMixin:
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["active_step"] = getattr(self, "active_step", 1)
        context["image_error"] = getattr(self, "image_error", "")
        return context

    def get_form_error_step(self, form):
        for step, fields in ADVERTISEMENT_FORM_STEP_FIELDS.items():
            if any(field in form.errors for field in fields):
                return step
        return 1

    def form_invalid(self, form):
        if not hasattr(self, "active_step"):
            self.active_step = self.get_form_error_step(form)
        return super().form_invalid(form)


class HomeView(UserStateMixin, ListView):
    template_name = "advertisements/home.html"
    context_object_name = "ads"
    paginate_by = 16

    def get_queryset(self):
        return Advertisement.objects.visible().premium_first()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["categories"] = Category.objects.filter(is_active=True)[:10]
        context["approved_count"] = Advertisement.objects.public().count()
        context["public_telegram_url"] = getattr(settings, "PUBLIC_TELEGRAM_URL", "")
        context["admin_telegram_url"] = telegram_profile_url(
            getattr(settings, "ADMIN_TELEGRAM_USERNAME", "")
        )
        return self.add_user_state(context, context["ads"])


class SearchView(UserStateMixin, ListView):
    template_name = "advertisements/search.html"
    context_object_name = "ads"
    paginate_by = 12

    def get_queryset(self):
        queryset = Advertisement.objects.visible().premium_first()
        self.filterset = AdvertisementFilter(self.request.GET, queryset=queryset)
        return self.filterset.qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filter"] = self.filterset
        return self.add_user_state(context, context["ads"])


class AdvertisementDetailView(DetailView):
    model = Advertisement
    template_name = "advertisements/detail.html"
    context_object_name = "ad"

    def get_queryset(self):
        queryset = Advertisement.objects.select_related(
            "owner",
            "owner__profile",
            "category",
        ).prefetch_related("images")
        if self.request.user.is_staff:
            return queryset
        public_filter = Q(
            status=Advertisement.Status.APPROVED,
            owner__profile__can_publish_ads=True,
        )
        if self.request.user.is_authenticated:
            return queryset.filter(public_filter | Q(owner=self.request.user))
        return queryset.filter(public_filter)

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        self.record_view(obj)
        return obj

    def record_view(self, ad):
        request = self.request
        if not request.session.session_key:
            request.session.save()
        since = timezone.now() - timedelta(minutes=30)
        qs = AdvertisementView.objects.filter(advertisement=ad, created_at__gte=since)
        if request.user.is_authenticated:
            qs = qs.filter(user=request.user)
        else:
            qs = qs.filter(
                ip_address=client_ip(request),
                session_key=request.session.session_key,
            )
        if not qs.exists():
            AdvertisementView.objects.create(
                advertisement=ad,
                user=request.user if request.user.is_authenticated else None,
                ip_address=client_ip(request),
                session_key=request.session.session_key or "",
            )
            Advertisement.objects.filter(pk=ad.pk).update(
                views_count=F("views_count") + 1
            )
            ad.views_count += 1

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        ad = self.object
        user = self.request.user
        context["report_form"] = ReportForm()
        context["liked"] = (
            user.is_authenticated and Like.objects.filter(user=user, advertisement=ad).exists()
        )
        context["favorited"] = (
            user.is_authenticated
            and Favorite.objects.filter(user=user, advertisement=ad).exists()
        )
        context["similar_ads"] = (
            Advertisement.objects.visible()
            .filter(category=ad.category)
            .exclude(pk=ad.pk)
            .premium_first()[:4]
        )
        return context


class OwnerRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        obj = self.get_object()
        return obj.owner == self.request.user or self.request.user.is_staff


@method_decorator(ratelimit(key="user", rate="10/h", method="POST", block=True), name="dispatch")
class AdvertisementCreateView(LoginRequiredMixin, AdvertisementFormStepMixin, CreateView):
    model = Advertisement
    form_class = AdvertisementForm
    template_name = "advertisements/form.html"

    def get_initial(self):
        profile = self.request.user.profile
        return {
            "first_name": self.request.user.first_name,
            "last_name": self.request.user.last_name,
            "phone": profile.phone,
            "telegram": profile.telegram,
        }

    @transaction.atomic
    def form_valid(self, form):
        images = self.request.FILES.getlist("images")
        if not images:
            message = "Kamida 1 ta rasm yuklang."
            self.active_step = 3
            self.image_error = message
            form.add_error(None, message)
            return self.form_invalid(form)
        if len(images) > 10:
            message = "Maksimum 10 ta rasm yuklash mumkin."
            self.active_step = 3
            self.image_error = message
            form.add_error(None, message)
            return self.form_invalid(form)
        try:
            for image in images:
                validate_ad_image(image)
        except ValidationError as exc:
            self.active_step = 3
            self.image_error = " ".join(exc.messages)
            form.add_error(None, exc)
            return self.form_invalid(form)

        form.instance.owner = self.request.user
        form.instance.status = Advertisement.Status.PENDING
        form.instance.working_hours = "Kelishiladi"
        form.instance.available_days = "Kelishiladi"
        form.instance.location_text = f"{form.instance.region}, {form.instance.city}"
        form.instance.contact_method = Advertisement.ContactMethod.BOTH
        form.instance.service_at_my_place = True
        form.instance.service_outcall = True
        self.object = form.save()
        for index, image in enumerate(images):
            AdvertisementImage.objects.create(
                advertisement=self.object,
                image=image,
                is_main=index == 0,
                order=index,
            )
        messages.success(self.request, "Anketa moderatsiyaga yuborildi.")
        telegram_link = ad_submission_telegram_link(self.request, self.object)
        if telegram_link and getattr(settings, "AD_SUBMISSION_REDIRECT_TO_TELEGRAM", True):
            return redirect(telegram_link)
        return redirect(self.get_success_url())

    def get_success_url(self):
        return reverse("advertisements:submitted", kwargs={"pk": self.object.pk})


class AdvertisementSubmittedView(LoginRequiredMixin, TemplateView):
    template_name = "advertisements/submitted.html"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        self.ad = get_object_or_404(
            Advertisement,
            pk=kwargs["pk"],
            owner=request.user,
        )
        return super().dispatch(request, *args, **kwargs)

    def get_telegram_link(self):
        return ad_submission_telegram_link(self.request, self.ad)

    def get(self, request, *args, **kwargs):
        telegram_link = self.get_telegram_link()
        if telegram_link and getattr(settings, "AD_SUBMISSION_REDIRECT_TO_TELEGRAM", True):
            return redirect(telegram_link)
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["ad"] = self.ad
        context["telegram_link"] = self.get_telegram_link()
        context["admin_username"] = getattr(settings, "ADMIN_TELEGRAM_USERNAME", "")
        context["bot_username"] = getattr(settings, "AD_SUBMISSION_TELEGRAM_USERNAME", "")
        return context


@method_decorator(ratelimit(key="user", rate="30/h", method="POST", block=True), name="dispatch")
class AdvertisementUpdateView(LoginRequiredMixin, OwnerRequiredMixin, AdvertisementFormStepMixin, UpdateView):
    model = Advertisement
    form_class = AdvertisementForm
    template_name = "advertisements/form.html"
    success_url = reverse_lazy("advertisements:my_ads")

    def get_queryset(self):
        return Advertisement.objects.prefetch_related("images")

    @transaction.atomic
    def form_valid(self, form):
        images = self.request.FILES.getlist("images")
        existing_count = self.object.images.count()
        if existing_count + len(images) > 10:
            message = "Jami rasm soni 10 tadan oshmasin."
            self.active_step = 3
            self.image_error = message
            form.add_error(None, message)
            return self.form_invalid(form)
        try:
            for image in images:
                validate_ad_image(image)
        except ValidationError as exc:
            self.active_step = 3
            self.image_error = " ".join(exc.messages)
            form.add_error(None, exc)
            return self.form_invalid(form)

        form.instance.status = Advertisement.Status.PENDING
        form.instance.published_at = None
        response = super().form_valid(form)
        start = existing_count
        for index, image in enumerate(images, start=start):
            AdvertisementImage.objects.create(
                advertisement=self.object,
                image=image,
                is_main=(start == 0 and index == 0),
                order=index,
            )
        messages.success(self.request, "Anketa yangilandi va moderatsiyaga yuborildi.")
        return response


class AdvertisementDeleteView(LoginRequiredMixin, OwnerRequiredMixin, DeleteView):
    model = Advertisement
    template_name = "advertisements/delete.html"
    success_url = reverse_lazy("advertisements:my_ads")


class MyAdvertisementsView(LoginRequiredMixin, ListView):
    template_name = "advertisements/my_ads.html"
    context_object_name = "ads"

    def get_queryset(self):
        return self.request.user.advertisements.select_related("category").prefetch_related(
            "images"
        )


class FavoriteAdvertisementsView(LoginRequiredMixin, ListView):
    template_name = "advertisements/favorites.html"
    context_object_name = "favorites"

    def get_queryset(self):
        return (
            Favorite.objects.filter(user=self.request.user)
            .filter(
                advertisement__status=Advertisement.Status.APPROVED,
                advertisement__owner__profile__can_publish_ads=True,
            )
            .select_related("advertisement", "advertisement__category")
            .prefetch_related("advertisement__images")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        ad_ids = [favorite.advertisement_id for favorite in context["favorites"]]
        context["liked_ids"] = set(
            Like.objects.filter(user=self.request.user, advertisement_id__in=ad_ids)
            .values_list("advertisement_id", flat=True)
        )
        context["favorite_ids"] = set(ad_ids)
        return context


@require_POST
@ratelimit(key="ip", rate="5/m", method="POST", block=True)
def report_ad(request, pk):
    ad = get_object_or_404(Advertisement.objects.public(), pk=pk)
    form = ReportForm(request.POST)
    if form.is_valid():
        report = form.save(commit=False)
        report.advertisement = ad
        report.reporter = request.user if request.user.is_authenticated else None
        report.save()
        messages.success(request, "Shikoyat yuborildi.")
    else:
        messages.error(request, "Shikoyat formasi xato to'ldirilgan.")
    return redirect(ad.get_absolute_url())


@never_cache
def serve_ad_image(request, pk):
    image = get_object_or_404(
        AdvertisementImage.objects.select_related("advertisement__owner__profile"), pk=pk
    )
    ad = image.advertisement
    profile = getattr(ad.owner, "profile", None)
    if not (
        request.user.is_staff or (request.user.is_authenticated and ad.owner_id == request.user.pk)
        or (ad.status == Advertisement.Status.APPROVED and profile and profile.can_publish_ads)
    ):
        raise Http404
    if not image.image_data:
        if image.image:
            try:
                response = FileResponse(image.image.open("rb"), content_type="image/jpeg")
            except FileNotFoundError:
                raise Http404
            response["Content-Security-Policy"] = "default-src 'none'; sandbox"
            return response
        raise Http404
    response = HttpResponse(
        bytes(image.image_data),
        content_type=image.image_content_type or "application/octet-stream",
    )
    response["Content-Security-Policy"] = "default-src 'none'; sandbox"
    return response


@require_POST
@login_required
def delete_image(request, pk):
    image = get_object_or_404(AdvertisementImage, pk=pk)
    if image.advertisement.owner != request.user and not request.user.is_staff:
        raise PermissionDenied
    ad = image.advertisement
    if ad.images.count() <= 1:
        messages.error(request, "Kamida bitta rasm qolishi kerak.")
        return redirect("advertisements:update", pk=ad.pk)
    image.delete()
    if not ad.images.filter(is_main=True).exists():
        first = ad.images.first()
        first.is_main = True
        first.save(update_fields=["is_main"])
    messages.success(request, "Rasm o'chirildi.")
    return redirect("advertisements:update", pk=ad.pk)
